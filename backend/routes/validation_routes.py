import json
from latex_steps import latex_to_sympy_str
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import null
from sqlalchemy.orm import Session, selectinload
from pydantic import BaseModel, StrictBool
from typing import Optional
from database import get_db
from models import Question, Submission, StepLog, User
from auth import get_current_user
from validation_engine import build_learning_feedback, get_hint, validate_steps
from question_reference import stored_reference
from step_checks import REVIEW, summarize
from syllabus_engine import build_validation_notes, analyze_question_text, deserialize_concept_tags
from error_classifier import classify_error

router = APIRouter(prefix="/api", tags=["validation"])


def _check_integrity(
    steps: list[str],
    is_correct: bool,
    score: float | None,
    time_taken: int,
    prior_submission_count: int,
) -> tuple[str | None, str | None]:
    """
    Analyse a submission for academic integrity signals.
    Returns (flag_type, reason) or (None, None) if clean.

    Rules:
    1. single_step      — only one step submitted that is also the final answer
    2. too_fast         — submitted in under 20 seconds
    3. perfect_first_attempt — first ever attempt, 100% score, all steps valid
    """
    if len(steps) == 1 and is_correct:
        return (
            "single_step",
            "Only one step was submitted and it was marked correct. "
            "A worked solution typically requires multiple steps.",
        )

    if time_taken > 0 and time_taken < 20:
        return (
            "too_fast",
            f"Solution submitted in {time_taken}s. "
            "Genuine working typically takes longer than 20 seconds.",
        )

    if prior_submission_count == 0 and is_correct and round(score) == 100:
        return (
            "perfect_first_attempt",
            "First ever attempt on this question was submitted with a perfect score. "
            "This may indicate the answer was obtained from an external source.",
        )

    return (None, None)


def _award_xp(user, amount):
    previous = user.level
    user.xp += amount
    user.level = 1 + user.xp // 1000
    return user.level > previous


class ValidateRequest(BaseModel):
    question_id: int
    steps: list[str]
    latex_steps: Optional[list[str]] = None   # visual-editor LaTeX steps
    time_taken: int = 0


class HintRequest(BaseModel):
    question_id: int
    step_number: int = 0


def _resolve_user(user_data: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Resolve JWT payload to a full User ORM object."""
    user = db.query(User).filter(User.id == int(user_data["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/validate")
def validate_solution(
    req: ValidateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    # Get the question
    question = db.query(Question).filter(Question.id == req.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # ── Assignment window check ──────────────────────────────────────────────
    # Students can only submit if the question's assignment window is open.
    # Teachers and questions not in any assignment are unaffected.
    if current_user.role == "student":
        from routes.class_routes import check_assignment_window
        check_assignment_window(req.question_id, current_user.id, db)
    # ─────────────────────────────────────────────────────────────────────────

    submitted = [s.strip() for s in (req.latex_steps or req.steps) if s.strip()]
    if not submitted:
        raise HTTPException(status_code=400, detail="No steps provided")
    if any(len(s) > 500 for s in submitted):
        raise HTTPException(status_code=422, detail="Keep each step within 500 characters.")
    steps = [latex_to_sympy_str(s) for s in submitted] if req.latex_steps else submitted
    reference = stored_reference(db, question)
    result = validate_steps(steps, question.problem_expr, reference=reference)
    # Keep the submitted notation for review. Converting LaTeX can lose information.
    for row, original in zip(result["steps"], submitted):
        row["expression"] = original
    analysis = analyze_question_text(question.title, question.problem_expr, question.topic)
    problem_type = reference["domain"]
    is_correct = result["verdict"] == "Correct"
    score = result["score"]

    # Compute attempt number for this student+question
    prior_attempt_count = db.query(Submission).filter(
        Submission.user_id    == current_user.id,
        Submission.question_id == question.id,
    ).count()

    submission = Submission(
        user_id        = current_user.id,
        question_id    = question.id,
        steps_json     = json.dumps(submitted),
        verdict        = result["verdict"],
        is_correct     = is_correct,
        score          = score if score is not None else 0.0,
        time_taken     = req.time_taken,
        attempt_number = prior_attempt_count + 1,
    )
    db.add(submission)

    db.flush()
    xp_gained = result["xp"]
    leveled_up = _award_xp(current_user, xp_gained)

    flag, flag_reason = _check_integrity(
        steps         = submitted,
        is_correct    = is_correct,
        score         = score,
        time_taken    = req.time_taken,
        prior_submission_count = prior_attempt_count,
    )
    if flag:
        submission.integrity_flag = flag
        submission.flag_reason = flag_reason

    for step_result in result["steps"]:
        error_type = None
        if step_result["valid"] is False:
            error_type = classify_error(step_result.get("error"))

        step_log = StepLog(
            submission_id = submission.id,
            step_number   = step_result["step"],
            expression    = step_result["expression"],
            is_valid      = step_result["valid"] if step_result["valid"] is not None else null(),
            error_message = step_result.get("error"),
            error_type    = error_type,
        )
        db.add(step_log)
    db.commit()

    return {
        "submission_id": submission.id,
        "steps": result["steps"],
        "verdict": result["verdict"],
        "score": score,
        "correct_answer": result.get("correct_answer"),
        "error": result.get("error"),
        "feedback": build_learning_feedback(
            result,
            question.topic or analysis.topic,
            problem_type,
        ),
        "question_analysis": {
            "subject": question.subject or analysis.subject,
            "topic": question.topic or analysis.topic,
            "unit_name": question.unit_name or analysis.unit_name,
            "problem_type": question.problem_type or problem_type,
            "validation_strategy": reference["kind"],
            "concept_tags": deserialize_concept_tags(question.concept_tags) or analysis.concept_tags,
            "analysis_confidence": question.analysis_confidence or analysis.confidence,
            "notes": build_validation_notes(analysis),
        },
        "gamification": {
            "xp_gained": xp_gained,
            "total_xp": current_user.xp,
            "level": current_user.level,
            "leveled_up": leveled_up
        },
        "solution_steps": reference["solution_steps"],
        "reference_status": reference["status"],
        "evaluation_mode": "symbolic" if reference["status"] == "verified" and reference["kind"] != "manual" else "teacher_review",
        "overall_feedback": result.get("overall_feedback"),
        "integrity_flag": flag,
        "flag_reason": flag_reason,
        "attempt_number": submission.attempt_number,
    }


@router.post("/hint")
async def get_hint_for_question(
    req: HintRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    question = db.query(Question).filter(Question.id == req.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    hint = get_hint(question.problem_expr, req.step_number)

    # Ask AI for relevant formulas to solve this problem
    from ai_engine import get_ai_response
    formula_system = (
        "You are a mathematics tutor. Given a math problem, list the key formulas a student needs to solve it. "
        "Return a JSON object with exactly two keys:\n"
        "  \"formulas\": an array of objects, each with \"name\" (formula name) and \"latex\" (the formula in LaTeX).\n"
        "  \"approach\": one sentence describing the overall approach.\n"
        "Return only valid JSON, no markdown fences."
    )
    formula_prompt = f"Problem: {question.problem_expr}\nTopic: {question.topic or ''}"

    formulas = []
    approach = ""
    try:
        raw = await get_ai_response(formula_prompt, formula_system)
        import json as _json
        # strip markdown fences if present
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
            clean = clean.strip()
        parsed = _json.loads(clean)
        formulas = parsed.get("formulas", [])
        approach = parsed.get("approach", "")
    except Exception:
        pass

    # ── Offline fallback hints when AI is unavailable ─────────────────────
    if not approach and not formulas:
        topic_lower = (question.topic or "").lower()
        problem_lower = (question.problem_expr or "").lower()
        if "integral" in problem_lower or "integrate" in problem_lower or "calculus" in topic_lower:
            approach = "Apply the appropriate integration rule (power rule, substitution, or integration by parts)."
            formulas = [
                {"name": "Power Rule", "latex": "\\int x^n\\,dx = \\frac{x^{n+1}}{n+1} + C"},
                {"name": "Definite Integral", "latex": "\\int_a^b f(x)\\,dx = F(b) - F(a)"},
            ]
        elif "fourier" in problem_lower or "series" in topic_lower:
            approach = "Identify whether f(x) is odd, even, or neither, then compute the Fourier coefficients."
            formulas = [
                {"name": "a₀", "latex": "a_0 = \\frac{1}{\\pi}\\int_{-\\pi}^{\\pi} f(x)\\,dx"},
                {"name": "aₙ", "latex": "a_n = \\frac{1}{\\pi}\\int_{-\\pi}^{\\pi} f(x)\\cos nx\\,dx"},
                {"name": "bₙ", "latex": "b_n = \\frac{1}{\\pi}\\int_{-\\pi}^{\\pi} f(x)\\sin nx\\,dx"},
            ]
        elif "laplace" in problem_lower or "transform" in topic_lower:
            approach = "Look up the standard Laplace transform table entry, then apply linearity and shifting properties."
            formulas = [
                {"name": "Definition", "latex": "\\mathcal{L}\\{f(t)\\} = \\int_0^\\infty e^{-st} f(t)\\,dt"},
                {"name": "eᵃᵗ", "latex": "\\mathcal{L}\\{e^{at}\\} = \\frac{1}{s-a}"},
            ]
        elif "matrix" in problem_lower or "matrices" in topic_lower:
            approach = "Set up the characteristic equation det(A − λI) = 0 to find eigenvalues, then solve for eigenvectors."
            formulas = [
                {"name": "Characteristic Eq", "latex": "\\det(A - \\lambda I) = 0"},
            ]
        elif "probabilit" in problem_lower or "probability" in topic_lower:
            approach = "Count the favorable outcomes and divide by the total number of equally likely outcomes."
            formulas = [
                {"name": "Classical Probability", "latex": "P(A) = \\frac{\\text{favorable outcomes}}{\\text{total outcomes}}"},
            ]
        else:
            approach = "Break the problem into smaller steps. Identify what formula or rule applies, then substitute and simplify."

    return {"hint": hint, "formulas": formulas, "approach": approach}


class StepHintRequest(BaseModel):
    question_id: int
    step_index: int        # 0-based index of the step the student wants a hint for
    latex_steps: list[str] # all steps entered so far (LaTeX)


@router.post("/step-hint")
async def get_step_hint(
    req: StepHintRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    question = db.query(Question).filter(Question.id == req.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Convert submitted steps to readable strings
    steps_text = [latex_to_sympy_str(s) for s in req.latex_steps if s.strip()]
    current_step = steps_text[req.step_index] if req.step_index < len(steps_text) else ""

    from ai_engine import get_ai_response
    system_prompt = (
        "You are a helpful mathematics tutor. "
        "Given a problem and the student's work so far, suggest a short, clear hint for what the next step should be. "
        "Do NOT give the full answer. Give only a one or two sentence guiding hint. Be encouraging."
    )
    steps_summary = "\n".join(f"Step {i+1}: {s}" for i, s in enumerate(steps_text))
    user_prompt = (
        f"Problem: {question.problem_expr}\n"
        f"Student's steps so far:\n{steps_summary if steps_summary else '(none yet)'}\n"
        f"The student is currently on step {req.step_index + 1}. "
        "What should their next step be? Give a short hint only."
    )

    hint = await get_ai_response(user_prompt, system_prompt)
    # Fallback when all AI providers are unavailable
    if not hint or hint.startswith("Error: All AI systems"):
        from validation_engine import get_hint as get_local_hint
        hint = get_local_hint(question.problem_expr, req.step_index)
    # Final safety net: always return a non-empty string
    if not hint:
        step_num = req.step_index + 1
        hint = (
            f"Think about what operation comes next at step {step_num}. "
            "Review the formula and check whether you need to simplify, substitute, or evaluate at the limits."
        )
    return {"hint": hint}


def _logged_steps(submission):
    return [
        {"step": row.step_number, "expression": row.expression,
         "valid": row.is_valid, "error": row.error_message}
        for row in sorted(submission.step_logs, key=lambda row: row.step_number)
    ]


@router.get("/reviews")
def pending_reviews(db: Session = Depends(get_db), current_user: User = Depends(_resolve_user)):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Teacher access required")
    attempts = db.query(Submission).join(Question).options(
        selectinload(Submission.step_logs), selectinload(Submission.user), selectinload(Submission.question)
    ).filter(Question.created_by == current_user.id, Submission.verdict == REVIEW).order_by(
        Submission.submitted_at
    ).all()
    return [{
        "id": attempt.id, "student": attempt.user.username, "problem": attempt.question.problem_expr,
        "question": attempt.question.title, "steps": _logged_steps(attempt),
        "answer": json.loads(attempt.question.reference_json or "{}").get("correct_answer"),
    } for attempt in attempts]


class ReviewDecision(BaseModel):
    decisions: dict[int, StrictBool]
    complete: StrictBool


@router.post("/reviews/{submission_id}")
def resolve_review(submission_id: int, req: ReviewDecision, db: Session = Depends(get_db),
                   current_user: User = Depends(_resolve_user)):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Teacher access required")
    attempt = db.query(Submission).join(Question).filter(
        Submission.id == submission_id, Question.created_by == current_user.id
    ).with_for_update().first()
    if not attempt:
        raise HTTPException(status_code=404, detail="Submission not found")
    if attempt.verdict != REVIEW:
        raise HTTPException(status_code=409, detail="This submission has already been graded.")
    pending = {row.step_number: row for row in attempt.step_logs if row.is_valid is None}
    if req.decisions.keys() != pending.keys():
        raise HTTPException(status_code=422, detail="Please decide each pending step and only those steps.")
    for number, row in pending.items():
        row.is_valid = req.decisions[number]
        row.error_message = "Approved by your teacher." if row.is_valid else "Your teacher marked this step incorrect."
        row.error_type = None if row.is_valid else "other"
    verdict, score, xp = summarize(_logged_steps(attempt), req.complete)
    attempt.verdict, attempt.score, attempt.is_correct = verdict, score, verdict == "Correct"
    student = db.query(User).filter_by(id=attempt.user_id).with_for_update().one()
    _award_xp(student, xp)
    db.commit()
    return {"verdict": verdict, "score": score}


@router.get("/submissions")
def get_submissions(
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    submissions = db.query(Submission).filter(
        Submission.user_id == current_user.id
    ).order_by(Submission.submitted_at.desc()).all()

    return [
        {
            "id": s.id,
            "question_id": s.question_id,
            "question_title": s.question.title if s.question else "Unknown",
            "is_correct": s.reported_correct,
            "verdict": s.verdict or ("Correct" if s.is_correct else "Incorrect"),
            "score": s.reported_score,
            "time_taken": s.time_taken,
            "steps": json.loads(s.steps_json),
            "submitted_at": str(s.submitted_at)
        }
        for s in submissions
    ]


@router.get("/submissions/{submission_id}")
def get_submission_detail(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    submission = db.query(Submission).filter(
        Submission.id == submission_id,
        Submission.user_id == current_user.id
    ).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    steps = _logged_steps(submission)
    question = submission.question
    reference = stored_reference(db, question) if question else {}

    return {
        "id": submission.id,
        "question_id": submission.question_id,
        "question_title": question.title if question else "Unknown",
        "problem_expr": question.problem_expr if question else "",
        "topic": question.topic if question else "",
        "subject": question.subject if question else "",
        "unit_name": question.unit_name if question else "",
        "validation_strategy": question.validation_strategy if question else "",
        "is_correct": submission.reported_correct,
        "score": submission.reported_score,
        "time_taken": submission.time_taken,
        "submitted_at": str(submission.submitted_at),
        "steps": steps,
        "verdict": submission.verdict or ("Correct" if submission.is_correct else "Incorrect"),
        "correct_answer": reference.get("correct_answer"),
        "reference_status": reference.get("status"),
    }


@router.delete("/submissions/{submission_id}")
def delete_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    submission = db.query(Submission).filter(
        Submission.id == submission_id,
        Submission.user_id == current_user.id
    ).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    db.delete(submission)
    db.commit()
    return {"message": "Submission deleted successfully"}


class VisionRequest(BaseModel):
    image_b64: str


@router.post("/vision-parse")
async def vision_parse_math(
    req: VisionRequest,
    current_user: User = Depends(_resolve_user)
):
    """Use the configured AI provider to ingest handwritten math images."""
    from ai_engine import get_ai_response
    
    system_prompt = """
    You are the SAGE Vision Ingest Module. 
    Analyze the provided image (represented by base64) of a mathematical derivation.
    Extract the symbolic steps line-by-line.
    Output a JSON object ONLY with:
    {
      "steps": ["step1", "step2", ...],
      "confidence": 0.95
    }
    Convert to SymPy-readable format (e.g. x**2, integrate(x, x), etc).
    """
    
    # Simulation: We send the request to the AI engine.
    # In a production environment, we'd pass the actual base64 to a vision-capable model.
    full_str = str(req.image_b64)
    short_str = full_str[0:100] if len(full_str) > 100 else full_str
    prompt = f"Extract steps from this mathematical image (Base64 data provided: {short_str}...)"
    response_text = await get_ai_response(prompt, system_prompt)

    if not response_text:
        return {"steps": [], "error": "AI providers are currently unavailable."}

    try:
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        data = json.loads(response_text)
        return data
    except Exception as e:
        return {"steps": [], "error": f"Failed to parse neural vision: {str(e)}"}
