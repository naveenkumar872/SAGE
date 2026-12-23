import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import User, Question, Submission, StepLog
from auth import get_current_user
from error_classifier import get_category_label, get_category_desc, ERROR_CATEGORIES

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _resolve_user(user_data: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Resolve JWT payload to a full User ORM object."""
    user = db.query(User).filter(User.id == int(user_data["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/teacher")
def teacher_dashboard(
    class_id: int = None,   # optional — filter to a specific class
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can access this dashboard")

    from models import Class, ClassMember

    # ── Resolve student scope ──────────────────────────────────────────────────
    # If class_id provided, only show students in that class (and verify it's theirs)
    if class_id:
        cls = db.query(Class).filter(
            Class.id == class_id,
            Class.teacher_id == current_user.id
        ).first()
        if not cls:
            raise HTTPException(status_code=404, detail="Class not found or not yours")

        member_ids = [m.student_id for m in db.query(ClassMember).filter(
            ClassMember.class_id == class_id
        ).all()]
        students = db.query(User).filter(
            User.id.in_(member_ids),
            User.role == "student"
        ).all() if member_ids else []
    else:
        # No filter — show all students across all teacher's classes
        # Gather all student IDs in any class this teacher owns
        teacher_class_ids = [c.id for c in db.query(Class).filter(
            Class.teacher_id == current_user.id
        ).all()]
        if teacher_class_ids:
            member_ids = [m.student_id for m in db.query(ClassMember).filter(
                ClassMember.class_id.in_(teacher_class_ids)
            ).all()]
            students = db.query(User).filter(
                User.id.in_(member_ids),
                User.role == "student"
            ).all() if member_ids else []
        else:
            # Teacher has no classes yet — fall back to all students
            students = db.query(User).filter(User.role == "student").all()

    student_ids = [s.id for s in students]

    # ── Submissions scoped to these students ──────────────────────────────────
    if student_ids:
        submissions = db.query(Submission).filter(
            Submission.user_id.in_(student_ids)
        ).order_by(Submission.submitted_at.desc()).all()
    else:
        submissions = []

    # ── Student stats ─────────────────────────────────────────────────────────
    student_stats = []
    for student in students:
        student_submissions = [s for s in submissions if s.user_id == student.id]
        total   = len(student_submissions)
        correct = sum(1 for s in student_submissions if s.is_correct)
        scores = [s.score for s in student_submissions if s.reported_score is not None]
        avg_score = sum(scores) / len(scores) if scores else 0

        student_stats.append({
            "id":                 student.id,
            "username":           student.username,
            "email":              student.email,
            "total_submissions":  total,
            "correct_submissions":correct,
            "accuracy":           round((correct / len(scores)) * 100, 1) if scores else 0,
            "avg_score":          round(avg_score, 1),
            "avg_attempts":       round(total / max(len(set(s.question_id for s in student_submissions)), 1), 1) if student_submissions else 0,
        })

    student_stats.sort(key=lambda s: s["accuracy"])

    # ── Overview counts ───────────────────────────────────────────────────────
    if class_id:
        # Questions scoped to this class via assignments
        from models import Assignment, AssignmentQuestion
        assignment_ids = [a.id for a in db.query(Assignment).filter(
            Assignment.class_id == class_id
        ).all()]
        if assignment_ids:
            q_ids = list(set(
                aq.question_id for aq in db.query(AssignmentQuestion).filter(
                    AssignmentQuestion.assignment_id.in_(assignment_ids)
                ).all()
            ))
            total_questions = len(q_ids)
        else:
            total_questions = 0
    else:
        total_questions = db.query(Question).filter(
            Question.created_by == current_user.id
        ).count()

    total_submissions = len(submissions)
    graded = sum(s.reported_score is not None for s in submissions)
    total_correct     = sum(1 for s in submissions if s.is_correct)

    # ── Recent submissions ────────────────────────────────────────────────────
    recent = []
    for s in submissions[:20]:
        recent.append({
            "id":           s.id,
            "student":      s.user.username if s.user else "Unknown",
            "question":     s.question.title if s.question else "Unknown",
            "is_correct":   s.reported_correct,
            "score":        s.reported_score,
            "submitted_at": str(s.submitted_at)
        })

    return {
        "overview": {
            "total_questions":    total_questions,
            "total_submissions":  total_submissions,
            "total_correct":      total_correct,
            "overall_accuracy":   round((total_correct / graded) * 100, 1) if graded else 0,
            "filtered_class_id":  class_id,
        },
        "student_stats":      student_stats,
        "recent_submissions": recent,
    }

@router.get("/student")
def student_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    submissions = db.query(Submission).filter(
        Submission.user_id == current_user.id
    ).order_by(Submission.submitted_at.desc()).all()

    total = len(submissions)
    correct = sum(1 for s in submissions if s.is_correct)
    scores = [s.score for s in submissions if s.reported_score is not None]
    avg_score = sum(scores) / len(scores) if scores else 0

    # Per-question breakdown
    question_stats = {}
    for s in submissions:
        if s.reported_score is None:
            continue
        qid = s.question_id
        if qid not in question_stats:
            question_stats[qid] = {
                "question_id": qid,
                "question_title": s.question.title if s.question else "Unknown",
                "attempts": 0,
                "best_score": 0,
                "solved": False,
                "scores_over_attempts": [],   # [score per attempt in order]
            }
        question_stats[qid]["attempts"] += 1
        question_stats[qid]["best_score"] = max(question_stats[qid]["best_score"], s.score)
        question_stats[qid]["scores_over_attempts"].append(round(s.score, 1))
        if s.is_correct:
            question_stats[qid]["solved"] = True

    recent = []
    for s in submissions[:10]:
        recent.append({
            "id": s.id,
            "question_id": s.question_id,
            "question_title": s.question.title if s.question else "Unknown",
            "is_correct": s.reported_correct,
            "score": s.reported_score,
            "steps": json.loads(s.steps_json),
            "submitted_at": str(s.submitted_at)
        })

    # Category Mastery Logic
    categories = {}
    for s in submissions:
        if s.reported_score is None:
            continue
        topic = s.question.topic if s.question else "General"
        if topic not in categories:
            categories[topic] = {"total": 0, "correct": 0}
        categories[topic]["total"] += 1
        if s.is_correct:
            categories[topic]["correct"] += 1
            
    mastery = {
        topic: round((stats["correct"] / stats["total"]) * 100, 1)
        for topic, stats in categories.items()
    }

    return {
        "overview": {
            "total_submissions": total,
            "correct_submissions": correct,
            "accuracy": round((correct / len(scores)) * 100, 1) if scores else 0,
            "avg_score": round(avg_score, 1),
            "xp": current_user.xp,
            "level": current_user.level
        },
        "question_stats": list(question_stats.values()),
        "recent_submissions": recent,
        "mastery": mastery
    }


from fastapi.responses import StreamingResponse
import io
import csv


def _build_error_profile(student_id: int, db: Session) -> dict:
    """
    Aggregate error_type counts for all invalid step logs belonging to a student.
    Returns a sorted list of error categories with counts and percentages.
    """
    # All invalid step logs for this student across all submissions
    rows = (
        db.query(StepLog.error_type, func.count(StepLog.id).label("count"))
        .join(Submission, Submission.id == StepLog.submission_id)
        .filter(
            Submission.user_id == student_id,
            StepLog.is_valid == False,
            StepLog.error_type.isnot(None),
        )
        .group_by(StepLog.error_type)
        .order_by(func.count(StepLog.id).desc())
        .all()
    )

    total_errors = sum(r.count for r in rows)

    profile = []
    for row in rows:
        pct = round((row.count / total_errors) * 100, 1) if total_errors else 0
        profile.append({
            "error_type":  row.error_type,
            "label":       get_category_label(row.error_type),
            "description": get_category_desc(row.error_type),
            "count":       row.count,
            "percentage":  pct,
        })

    return {
        "total_errors": total_errors,
        "top_mistake":  profile[0] if profile else None,
        "profile":      profile,
    }


@router.get("/student/error-profile")
def student_error_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Student views their own error profile."""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Students only")
    return _build_error_profile(current_user.id, db)


@router.get("/teacher/student/{student_id}/error-profile")
def teacher_student_error_profile(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher views the error profile of a specific student."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Teachers only")

    student = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    profile = _build_error_profile(student_id, db)
    profile["student_username"] = student.username
    return profile

@router.get("/teacher/question/{question_id}/step-analysis")
def get_question_step_analysis(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """
    For a given question, return per-step pass/fail statistics across
    all student submissions.  Used to render the heatmap in the teacher
    Question Bank view.
    """
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can view step analysis")

    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    # Pull all step_logs for every submission on this question
    logs = (
        db.query(StepLog)
        .join(Submission, Submission.id == StepLog.submission_id)
        .filter(Submission.question_id == question_id, StepLog.is_valid.isnot(None))
        .all()
    )

    if not logs:
        return {
            "question_id": question_id,
            "question_title": q.title,
            "total_submissions": 0,
            "steps": [],
        }

    # Aggregate by step_number
    step_map: dict[int, dict] = {}
    for log in logs:
        n = log.step_number or 0
        if n not in step_map:
            step_map[n] = {"step": n, "total": 0, "valid": 0, "invalid": 0}
        step_map[n]["total"] += 1
        if log.is_valid:
            step_map[n]["valid"] += 1
        else:
            step_map[n]["invalid"] += 1

    # Build sorted list with percentages
    steps = []
    for n in sorted(step_map.keys()):
        s = step_map[n]
        pct_valid = round((s["valid"] / s["total"]) * 100, 1) if s["total"] else 0
        steps.append({
            "step":        n,
            "total":       s["total"],
            "valid":       s["valid"],
            "invalid":     s["invalid"],
            "pct_valid":   pct_valid,
            "pct_invalid": round(100 - pct_valid, 1),
        })

    # Total unique submissions for this question
    total_submissions = (
        db.query(func.count(func.distinct(Submission.id)))
        .filter(Submission.question_id == question_id)
        .scalar()
    ) or 0

    # Find the most-failed step
    worst_step = min(steps, key=lambda s: s["pct_valid"]) if steps else None

    return {
        "question_id":       question_id,
        "question_title":    q.title,
        "total_submissions": total_submissions,
        "worst_step":        worst_step["step"] if worst_step else None,
        "steps":             steps,
    }


@router.get("/teacher/flagged")
def get_flagged_submissions(
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    """Return all submissions with an integrity flag, most recent first."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can access flagged submissions")

    flagged = (
        db.query(Submission)
        .filter(Submission.integrity_flag.isnot(None))
        .order_by(Submission.submitted_at.desc())
        .all()
    )

    FLAG_LABELS = {
        "single_step":           "Single Step Answer",
        "too_fast":              "Submitted Too Fast",
        "perfect_first_attempt": "Perfect First Attempt",
    }

    return {
        "flagged": [
            {
                "id":             s.id,
                "student":        s.user.username if s.user else "Unknown",
                "student_id":     s.user_id,
                "question":       s.question.title if s.question else "Unknown",
                "question_id":    s.question_id,
                "flag":           s.integrity_flag,
                "flag_label":     FLAG_LABELS.get(s.integrity_flag, s.integrity_flag),
                "flag_reason":    s.flag_reason,
                "score":          round(s.score, 1) if s.reported_score is not None else None,
                "is_correct":     s.reported_correct,
                "time_taken":     s.time_taken,
                "submitted_at":   str(s.submitted_at),
            }
            for s in flagged
        ],
        "total": len(flagged),
    }

@router.get("/teacher/report")
def download_teacher_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user)
):
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can access this report")

    submissions = db.query(Submission).order_by(Submission.submitted_at.desc()).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Submission ID", "Student Username", "Question Title", "Score", "Is Correct", "Submitted At"])
    
    for s in submissions:
        student_name = s.user.username if s.user else "Unknown"
        question_title = s.question.title if s.question else "Unknown"
        writer.writerow([s.id, student_name, question_title, s.reported_score, s.reported_correct, str(s.submitted_at)])
        
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=student_performance_report.csv"}
    )
