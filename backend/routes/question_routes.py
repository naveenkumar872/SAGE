import json
import re
from collections import Counter
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from pydantic import BaseModel, Field
from question_reference import generate_reference, stored_reference
from database import get_db
from models import Question, User
from auth import get_current_user
from syllabus_engine import (
    SUBJECTS,
    analyze_question_text,
    deserialize_concept_tags,
    serialize_concept_tags,
)

router = APIRouter(prefix="/api/questions", tags=["questions"])


class QuestionCreate(BaseModel):
    title: str
    problem_expr: str
    difficulty: str | None = None
    topic: str | None = None
    problem_type: str | None = None
    subject: str | None = None
    unit_name: str | None = None
    concept_tags: list[str] = []
    hints: list[str] = []
    allow_copy_paste: bool = True
    problem_image: str | None = None
    teacher_answer: str | None = Field(None, max_length=500)
    teacher_steps: list[str] = Field(default_factory=list, max_length=24)
    confirm_manual: bool = False


def _serialize_question(q: Question):
    return {
        "id": q.id,
        "title": q.title,
        "problem_expr": q.problem_expr,
        "difficulty": q.difficulty,
        "subject": q.subject,
        "topic": q.topic,
        "unit_name": q.unit_name,
        "concept_tags": deserialize_concept_tags(q.concept_tags),
        "problem_type": q.problem_type,
        "validation_strategy": q.validation_strategy,
        "analysis_confidence": q.analysis_confidence,
        "hints": json.loads(q.hints) if q.hints else [],
        "allow_copy_paste": q.allow_copy_paste,
        "problem_image": q.problem_image,
        "created_by": q.creator.username if q.creator else None,
        "created_at": str(q.created_at),
    }


def _resolve_user(user_data: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Resolve JWT payload to a full User ORM object."""
    user = db.query(User).filter(User.id == int(user_data["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("")
def list_questions(
    difficulty: str = None,
    topic: str = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    query = db.query(Question).options(joinedload(Question.creator))
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if topic and topic != "All":
        query = query.filter(Question.topic == topic)

    total = query.count()
    questions = (
        query.order_by(Question.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "questions": [_serialize_question(q) for q in questions],
        "total": total,
        "page": page,
        "pages": max(1, -(-total // limit)),  # ceiling division
    }


@router.get("/meta/syllabus")
def get_syllabus_meta():
    return {"subjects": SUBJECTS}


@router.post("/analyze")
def analyze_question_payload(req: QuestionCreate):
    analysis = analyze_question_text(req.title, req.problem_expr, req.topic)
    return {
        "analysis": analysis.to_dict(),
        "teacher_overrides": {
            "subject": req.subject,
            "topic": req.topic,
            "unit_name": req.unit_name,
            "problem_type": req.problem_type,
            "concept_tags": req.concept_tags,
        },
    }


class ParseImageRequest(BaseModel):
    image_b64: str


class NaturalQuestionFormatRequest(BaseModel):
    question: str


def _prepare_reference(req, analysis):
    domain = req.problem_type or analysis.strategy
    if not req.problem_type and domain == "general" and "=" in req.problem_expr:
        domain = "algebra"
    return json.loads(generate_reference(req.problem_expr, domain, req.title))


@router.post("/reference")
def preview_reference(req: QuestionCreate, current_user: User = Depends(_resolve_user)):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can preview answers")
    analysis = analyze_question_text(req.title, req.problem_expr, req.topic)
    return _prepare_reference(req, analysis)


def _fallback_format_natural_question(question: str) -> dict:
    text = (question or "").strip()
    lowered = text.lower()

    if any(token in lowered for token in ["coin", "toss", "heads", "tails"]):
        event = "heads" if "head" in lowered else "tails" if "tail" in lowered else "heads"
        title_event = "Heads" if event == "heads" else "Tails"
        return {
            "title": f"Probability of Getting {title_event}",
            "problem_expr": text,
            "difficulty": "easy",
            "topic": "Probability",
            "subject": "Probability and Statistics",
            "unit_name": "Probability",
            "problem_type": "stats",
            "concept_tags": ["probability", "sample space", "equally likely outcomes", "coin toss"],
            "hints": [
                "List the possible outcomes for one coin toss.",
                f"Count how many outcomes give {title_event.lower()}.",
                "Use probability = favorable outcomes / total outcomes.",
            ],
            "allow_copy_paste": True,
        }

    if any(token in lowered for token in ["card", "deck", "king", "queen", "ace"]):
        title = "Probability of Drawing a King" if "king" in lowered else "Card Probability"
        return {
            "title": title,
            "problem_expr": text,
            "difficulty": "easy",
            "topic": "Probability",
            "subject": "Probability and Statistics",
            "unit_name": "Probability",
            "problem_type": "stats",
            "concept_tags": ["probability", "sample space", "equally likely outcomes", "standard deck"],
            "hints": [
                "A standard deck has 52 cards.",
                "Count the favorable cards requested by the problem.",
                "Use probability = favorable outcomes / total outcomes.",
            ],
            "allow_copy_paste": True,
        }

    analysis = analyze_question_text(text, text, None)
    return {
        "title": text[:80] or "Untitled Question",
        "problem_expr": text,
        "difficulty": analysis.difficulty,
        "topic": analysis.topic,
        "subject": analysis.subject,
        "unit_name": analysis.unit_name,
        "problem_type": analysis.strategy,
        "concept_tags": analysis.concept_tags,
        "hints": [],
        "allow_copy_paste": True,
    }


def _extract_json_object(raw_text: str) -> dict | None:
    clean = (raw_text or "").strip()
    if not clean:
        return None
    if "```" in clean:
        parts = clean.split("```")
        clean = parts[1] if len(parts) > 1 else clean
        if clean.lstrip().startswith("json"):
            clean = clean.lstrip()[4:]
    start = clean.find("{")
    end = clean.rfind("}")
    if start >= 0 and end > start:
        clean = clean[start:end + 1]
    try:
        parsed = json.loads(clean)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


_TOOLS = {
    "integrate": ("integral", "integral"),
    "differentiate": ("derivative", "derivative"),
    "determinant": ("matrix", "determinant"),
    "solve_equation": ("algebra", "equation"),
    "solve_ode": ("ode", "ode"),
    "laplace": ("transform", "laplace"),
    "probability": ("stats", "probability"),
    "mean": ("stats", "mean"),
}


def _run_math_tool(question, call, title=""):
    """Only a supported operation and its input may come from the model."""
    if not isinstance(call, dict) or set(call) != {"name", "input"}:
        return None
    name, proposed = call["name"], call["input"]
    if not isinstance(name, str) or name not in _TOOLS or not isinstance(proposed, str):
        return None
    domain, kind = _TOOLS[name]
    if name in ("probability", "mean"):
        # Preserve the experiment, counts and conditions exactly.
        proposed = question
    if not proposed.strip() or len(proposed) > 500:
        return None
    if name not in ("probability", "mean"):
        # Reject changed numerical data. The teacher checks the interpretation
        # in the preview before creating a question.
        numbers = lambda text: Counter(re.findall(r"\d+(?:\.\d+)?", text))
        if numbers(question) != numbers(proposed):
            return None
        if not re.fullmatch(r"[a-zA-Z0-9.,+*/^=()\[\]\s-]+", proposed):
            return None
        if re.search(r"\by\s*\(", question) and not re.search(r"\by\s*\(", proposed):
            return None
    ref = json.loads(generate_reference(proposed, domain, title))
    if ref["status"] != "verified" or ref["kind"] != kind:
        return None
    return ref


@router.post("/format-natural")
async def format_natural_question(
    req: NaturalQuestionFormatRequest,
    current_user: User = Depends(_resolve_user),
):
    """A teacher can request a local math tool while formatting a new question."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can format questions")

    fallback = _fallback_format_natural_question(req.question)

    from ai_engine import get_ai_response

    system_prompt = (
        "You format teacher-authored math questions into app form fields. "
        "Do not solve the problem or provide any answer. "
        "Return ONLY JSON with keys: title, problem_expr, difficulty, topic, subject, "
        "unit_name, problem_type, concept_tags, hints, allow_copy_paste, tool. "
        "Request a math tool with tool={\"name\":\"integrate\",\"input\":\"integrate(x^2,(x,0,1))\"}. "
        "Use the actual problem data, including all bounds and conditions. Available tools and input forms are "
        "integrate: integrate(f,x) or integrate(f,(x,a,b)), differentiate: diff(f,x), "
        "solve_equation: an equation in x, solve_ode: dy/dx=f with any given y(a)=b, "
        "determinant: det(Matrix([[a,b],[c,d]])), laplace: L[f], probability or mean: original question. "
        "For unsupported or unclear problems set tool to null. "
        "problem_type must be one of: integral, series, transform, matrix, stats, vector, "
        "multivariable, ode, algebra, other. "
        "For simple probability questions, preserve the natural-language problem_expr and set problem_type to stats."
    )
    prompt = f"Format this question for the SAGE form:\n{req.question}"
    response_text = await get_ai_response(prompt, system_prompt)
    ai_fields = _extract_json_object(response_text)

    if not isinstance(ai_fields, dict) or not ai_fields:
        return {"fields": fallback, "source": "local"}

    fields = {**fallback, **{key: value for key, value in ai_fields.items()
                            if key in fallback and isinstance(value, type(fallback[key])) and value not in ("", [])}}
    computed = _run_math_tool(req.question, ai_fields.get("tool"), fields["title"])
    if not isinstance(fields.get("concept_tags"), list):
        fields["concept_tags"] = fallback["concept_tags"]
    if not isinstance(fields.get("hints"), list):
        fields["hints"] = fallback["hints"]
    # An AI rewrite must not change which event or conditions the teacher asked for.
    if computed:
        fields.update(problem_expr=computed["problem"], problem_type=computed["domain"])
    elif ai_fields.get("tool") is not None:
        # Never substitute the model's answer or a failed tool input.
        fields.update(problem_expr=req.question, problem_type=fallback["problem_type"])
    elif fallback["problem_type"] == "stats" or fields.get("problem_type") == "stats":
        fields["problem_expr"] = req.question
    else:
        fields["problem_expr"] = fields.get("problem_expr") or req.question
    return {"fields": fields, "source": "ai", "tool_result": computed}


@router.post("/parse-image")
async def parse_expression_image(
    req: ParseImageRequest,
    current_user: User = Depends(_resolve_user),
):
    """Use AI to extract a SymPy-compatible math expression from a base64 image."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can use this feature")

    from ai_engine import get_ai_response

    system_prompt = (
        "You are a math OCR engine. The user provides a base64-encoded image of a math problem. "
        "Extract all relevant information and return ONLY a JSON object with these fields:\n"
        '{"expression": "<sympy_expression>", "title": "<short question title>", '
        '"topic": "<math topic e.g. Calculus, Algebra, Differential Equations>", '
        '"difficulty": "<easy|medium|hard>", '
        '"problem_type": "<integral|series|ode|matrix|transform|algebra|geometry|other>", '
        '"confidence": 0.95}\n'
        "Convert the expression to SymPy-compatible syntax (e.g. x**2, integrate(x**2, (x, 0, 1)), sin(x), etc.). "
        "Return only the JSON object, no markdown fences."
    )
    prompt = f"Extract the math problem from this image. Image base64: data:image/png;base64,{req.image_b64}"
    response_text = await get_ai_response(prompt, system_prompt)

    if not response_text:
        return {"expression": "", "error": "AI providers are currently unavailable. Please enter the expression manually."}

    try:
        clean = response_text.strip()
        if "```" in clean:
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
            clean = clean.strip()
        data = json.loads(clean)
        return data
    except Exception as e:
        return {"expression": "", "error": f"Failed to parse image: {str(e)}"}


@router.get("/{question_id}/solution")
async def get_question_solution(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Student-facing explanation for a question, with text usable by TTS.
    
    Gate: students must have at least one submission attempt before accessing
    the solution. Teachers bypass this gate entirely.
    """
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can view solution explanations")

    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    # ── Solution Gate ──────────────────────────────────────────────────────
    # A student can view the solution if they have:
    #   (a) at least one submission attempt, OR
    #   (b) an approved teacher unlock request
    from models import Submission, SolutionUnlockRequest

    has_attempted = db.query(Submission).filter(
        Submission.user_id    == current_user.id,
        Submission.question_id == question_id,
    ).first()

    has_unlock = db.query(SolutionUnlockRequest).filter(
        SolutionUnlockRequest.student_id  == current_user.id,
        SolutionUnlockRequest.question_id == question_id,
        SolutionUnlockRequest.status      == "approved",
    ).first()

    if not has_attempted and not has_unlock:
        raise HTTPException(
            status_code=403,
            detail="solution_locked",
        )
    # ──────────────────────────────────────────────────────────────────────

    reference = stored_reference(db, q)
    steps = reference["solution_steps"]
    explanation = {
        "verified": "Each step follows from the facts and rules for this question.",
        "teacher_confirmed": "Your teacher provided this worked solution.",
        "needs_review": "A teacher needs to verify the solution for this question.",
    }[reference["status"]]
    return {
        "question": _serialize_question(q),
        "explanation": explanation,
        "steps": [f"{step['title']} — {step['detail']}" for step in steps],
        "voice_script": explanation,
        "correct_answer": reference["correct_answer"],
        "solution_steps": steps,
        "reference_status": reference["status"],
    }


@router.get("/{question_id}/answer")
def get_question_answer(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher-only: return the engine-computed correct answer for a question."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can view correct answers on question cards")

    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    ref = stored_reference(db, q)
    return {"question_id": question_id, "correct_answer": ref["correct_answer"],
            "strategy": ref["kind"], "reference_status": ref["status"]}


@router.get("/{question_id}")
def get_question(question_id: int, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    return _serialize_question(q)


@router.post("")
def create_question(
    req: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can create questions")

    analysis = analyze_question_text(req.title, req.problem_expr, req.topic)
    concept_tags = req.concept_tags or analysis.concept_tags
    reference = _prepare_reference(req, analysis)
    if reference["status"] != "verified":
        answer = (req.teacher_answer or "").strip()
        lines = [s.strip() for s in req.teacher_steps if s.strip()]
        if not req.confirm_manual or not answer or not lines or any(len(s) > 500 for s in lines):
            raise HTTPException(status_code=422, detail=(
                "Automatic verification is unavailable. Confirm a worked solution and answer for teacher grading."
            ))
        reference.update(status="teacher_confirmed", correct_answer=answer, solution_steps=[
            {"step": i, "title": "Teacher solution", "detail": line}
            for i, line in enumerate(lines, 1)
        ])

    question = Question(
        title=req.title,
        problem_expr=req.problem_expr,
        difficulty=req.difficulty or analysis.difficulty,
        subject=req.subject or analysis.subject,
        topic=req.topic or analysis.topic,
        unit_name=req.unit_name or analysis.unit_name,
        concept_tags=serialize_concept_tags(concept_tags),
        problem_type=reference["domain"],
        validation_strategy=reference["kind"],
        reference_json=json.dumps(reference, ensure_ascii=False),
        analysis_confidence=analysis.confidence,
        hints=json.dumps(req.hints),
        allow_copy_paste=req.allow_copy_paste,
        problem_image=req.problem_image,
        created_by=current_user.id
    )
    db.add(question)
    db.commit()
    db.refresh(question)

    return {
        "message": "Question created successfully",
        "reference_status": reference["status"],
        "question": _serialize_question(question)
    }


@router.delete("/{question_id}")
def delete_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can delete questions")

    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Remove dependent rows that the DB FK constraint would otherwise block.
    # Order matters: step_logs → submissions → assignment_questions → unlock_requests → question.
    from models import StepLog, Submission, AssignmentQuestion, SolutionUnlockRequest

    # 1. Delete step_logs for every submission on this question
    sub_ids = [s.id for s in db.query(Submission).filter(Submission.question_id == question_id).all()]
    if sub_ids:
        db.query(StepLog).filter(StepLog.submission_id.in_(sub_ids)).delete(synchronize_session=False)
        db.query(Submission).filter(Submission.question_id == question_id).delete(synchronize_session=False)

    # 2. Remove from any assignments
    db.query(AssignmentQuestion).filter(
        AssignmentQuestion.question_id == question_id
    ).delete(synchronize_session=False)

    # 3. Remove unlock requests
    db.query(SolutionUnlockRequest).filter(
        SolutionUnlockRequest.question_id == question_id
    ).delete(synchronize_session=False)

    db.delete(question)
    db.commit()
    return {"message": "Question deleted successfully"}
