"""
Class and Assignment routes for SAGE.

Classes  : teachers create, students join via a 6-char code.
Assignments : teachers create with an optional time window and a list of
              question IDs; students see only their assigned questions;
              the validate endpoint enforces the window.
"""

import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from auth import get_current_user
from database import get_db
from models import (
    Assignment,
    AssignmentQuestion,
    Class,
    ClassMember,
    Question,
    Submission,
    User,
)

router = APIRouter(prefix="/api", tags=["classes"])


# ── Auth helper ──────────────────────────────────────────────────────────────

def _resolve_user(
    user_data: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    user = db.query(User).filter(User.id == int(user_data["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ── Serialisers ──────────────────────────────────────────────────────────────

def _ser_class(cls: Class, member_count: int = 0) -> dict:
    return {
        "id":           cls.id,
        "name":         cls.name,
        "join_code":    cls.join_code,
        "teacher_id":   cls.teacher_id,
        "teacher_name": cls.teacher.username if cls.teacher else None,
        "member_count": member_count,
        "created_at":   str(cls.created_at),
    }


def _ser_assignment(a: Assignment) -> dict:
    now = datetime.now(timezone.utc)

    # Window status
    start = a.start_date.replace(tzinfo=timezone.utc) if a.start_date else None
    due   = a.due_date.replace(tzinfo=timezone.utc)   if a.due_date   else None

    if start and now < start:
        status = "upcoming"
    elif due and now > due:
        status = "closed"
    else:
        status = "active"

    return {
        "id":                  a.id,
        "title":               a.title,
        "class_id":            a.class_id,
        "teacher_id":          a.teacher_id,
        "start_date":          a.start_date.isoformat() if a.start_date else None,
        "due_date":            a.due_date.isoformat()   if a.due_date   else None,
        "allow_late":          a.allow_late,
        "leaderboard_enabled": a.leaderboard_enabled,
        "status":              status,
        "question_ids": [aq.question_id for aq in
                         sorted(a.questions, key=lambda q: q.order)],
        "question_count": len(a.questions),
        "created_at":    str(a.created_at),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  CLASS ROUTES
# ══════════════════════════════════════════════════════════════════════════════

class ClassCreate(BaseModel):
    name: str


class JoinClassRequest(BaseModel):
    join_code: str


@router.post("/classes")
def create_class(
    req: ClassCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher creates a new class."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can create classes")
    if not req.name.strip():
        raise HTTPException(status_code=400, detail="Class name cannot be empty")

    # Regenerate join code on the rare collision chance
    from models import _generate_join_code
    for _ in range(10):
        code = _generate_join_code()
        if not db.query(Class).filter(Class.join_code == code).first():
            break

    cls = Class(name=req.name.strip(), teacher_id=current_user.id, join_code=code)
    db.add(cls)
    db.commit()
    db.refresh(cls)
    return {"class": _ser_class(cls, member_count=0)}


@router.get("/classes")
def list_classes(
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """
    Teachers see all classes they own.
    Students see all classes they are members of.
    """
    if current_user.role == "teacher":
        classes = (
            db.query(Class)
            .options(joinedload(Class.teacher), joinedload(Class.members))
            .filter(Class.teacher_id == current_user.id)
            .order_by(Class.created_at.desc())
            .all()
        )
        return {"classes": [_ser_class(c, len(c.members)) for c in classes]}
    else:
        memberships = (
            db.query(ClassMember)
            .options(joinedload(ClassMember.cls).joinedload(Class.teacher),
                     joinedload(ClassMember.cls).joinedload(Class.members))
            .filter(ClassMember.student_id == current_user.id)
            .all()
        )
        return {"classes": [_ser_class(m.cls, len(m.cls.members)) for m in memberships]}


@router.get("/classes/{class_id}")
def get_class(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    cls = (
        db.query(Class)
        .options(joinedload(Class.teacher), joinedload(Class.members))
        .filter(Class.id == class_id)
        .first()
    )
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")

    # Access: teacher who owns it, or a member
    is_teacher = current_user.role == "teacher" and cls.teacher_id == current_user.id
    is_member  = any(m.student_id == current_user.id for m in cls.members)
    if not is_teacher and not is_member:
        raise HTTPException(status_code=403, detail="Not a member of this class")

    # Member list (teachers can see it, students see only count)
    members = []
    if is_teacher:
        members = [
            {"id": m.student_id, "username": m.student.username, "joined_at": str(m.joined_at)}
            for m in cls.members
        ]

    return {
        "class":   _ser_class(cls, len(cls.members)),
        "members": members,
    }


@router.post("/classes/join")
def join_class(
    req: JoinClassRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Student joins a class using its join code."""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can join classes")

    cls = db.query(Class).filter(
        Class.join_code == req.join_code.strip().upper()
    ).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Invalid join code")

    # Already a member?
    existing = db.query(ClassMember).filter(
        ClassMember.class_id   == cls.id,
        ClassMember.student_id == current_user.id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Already a member of this class")

    member = ClassMember(class_id=cls.id, student_id=current_user.id)
    db.add(member)
    db.commit()
    return {"message": f"Joined class '{cls.name}' successfully", "class": _ser_class(cls)}


@router.delete("/classes/{class_id}/members/{student_id}")
def remove_member(
    class_id: int,
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher removes a student from their class."""
    cls = db.query(Class).filter(Class.id == class_id).first()
    if not cls or cls.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your class")

    member = db.query(ClassMember).filter(
        ClassMember.class_id   == class_id,
        ClassMember.student_id == student_id,
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Student not in this class")

    db.delete(member)
    db.commit()
    return {"message": "Student removed"}


@router.delete("/classes/{class_id}")
def delete_class(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher deletes their class (cascades to members and assignments)."""
    cls = db.query(Class).filter(Class.id == class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    if cls.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your class")
    db.delete(cls)
    db.commit()
    return {"message": "Class deleted"}


# ══════════════════════════════════════════════════════════════════════════════
#  ASSIGNMENT ROUTES
# ══════════════════════════════════════════════════════════════════════════════

class AssignmentCreate(BaseModel):
    title:               str
    class_id:            int
    question_ids:        list[int]
    start_date:          Optional[str] = None   # ISO 8601 string or None
    due_date:            Optional[str] = None
    allow_late:          bool = False
    leaderboard_enabled: bool = False


def _parse_dt(val: Optional[str]) -> Optional[datetime]:
    """Parse an ISO date string to a naive UTC datetime, or return None."""
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt.replace(tzinfo=None)   # store as naive UTC in DB
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {val}")


@router.post("/assignments")
def create_assignment(
    req: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher creates an assignment for one of their classes."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can create assignments")

    cls = db.query(Class).filter(Class.id == req.class_id).first()
    if not cls or cls.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Class not found or not yours")

    if not req.question_ids:
        raise HTTPException(status_code=400, detail="Assignment must include at least one question")

    # Validate all question IDs exist
    for qid in req.question_ids:
        if not db.query(Question).filter(Question.id == qid).first():
            raise HTTPException(status_code=404, detail=f"Question {qid} not found")

    assignment = Assignment(
        title      = req.title.strip(),
        class_id   = req.class_id,
        teacher_id = current_user.id,
        start_date = _parse_dt(req.start_date),
        due_date   = _parse_dt(req.due_date),
        allow_late = req.allow_late,
        leaderboard_enabled = req.leaderboard_enabled,
    )
    db.add(assignment)
    db.flush()   # get assignment.id before adding children

    for order, qid in enumerate(req.question_ids):
        db.add(AssignmentQuestion(
            assignment_id = assignment.id,
            question_id   = qid,
            order         = order,
        ))

    db.commit()
    db.refresh(assignment)
    return {"assignment": _ser_assignment(assignment)}


@router.get("/assignments")
def list_assignments(
    class_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """
    Teachers: list all assignments for their classes (optionally filter by class).
    Students: list all active/upcoming assignments for classes they belong to.
    """
    if current_user.role == "teacher":
        q = (
            db.query(Assignment)
            .options(joinedload(Assignment.questions))
            .filter(Assignment.teacher_id == current_user.id)
        )
        if class_id:
            q = q.filter(Assignment.class_id == class_id)
        assignments = q.order_by(Assignment.created_at.desc()).all()

    else:
        # Collect class IDs the student belongs to
        memberships = db.query(ClassMember).filter(
            ClassMember.student_id == current_user.id
        ).all()
        class_ids = [m.class_id for m in memberships]
        if not class_ids:
            return {"assignments": []}

        q = (
            db.query(Assignment)
            .options(joinedload(Assignment.questions))
            .filter(Assignment.class_id.in_(class_ids))
        )
        if class_id:
            q = q.filter(Assignment.class_id == class_id)
        assignments = q.order_by(Assignment.due_date.asc().nullslast()).all()

    return {"assignments": [_ser_assignment(a) for a in assignments]}


@router.get("/assignments/{assignment_id}")
def get_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    assignment = (
        db.query(Assignment)
        .options(joinedload(Assignment.questions)
                 .joinedload(AssignmentQuestion.question))
        .filter(Assignment.id == assignment_id)
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    # Access check
    if current_user.role == "teacher":
        if assignment.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not your assignment")
    else:
        is_member = db.query(ClassMember).filter(
            ClassMember.class_id   == assignment.class_id,
            ClassMember.student_id == current_user.id,
        ).first()
        if not is_member:
            raise HTTPException(status_code=403, detail="Not in this class")

    # Serialise questions inline
    from routes.question_routes import _serialize_question
    questions = [
        _serialize_question(aq.question)
        for aq in sorted(assignment.questions, key=lambda q: q.order)
        if aq.question
    ]

    # For students: attach their own submission status per question
    if current_user.role == "student":
        for i, aq in enumerate(sorted(assignment.questions, key=lambda q: q.order)):
            sub = db.query(Submission).filter(
                Submission.user_id    == current_user.id,
                Submission.question_id == aq.question_id,
            ).order_by(Submission.submitted_at.desc()).first()
            questions[i]["my_submission"] = {
                "id":         sub.id if sub else None,
                "is_correct": sub.reported_correct if sub else None,
                "score":      sub.reported_score if sub else None,
                "submitted_at": str(sub.submitted_at) if sub else None,
            }

    ser = _ser_assignment(assignment)
    ser["questions"] = questions
    return {"assignment": ser}


@router.delete("/assignments/{assignment_id}")
def delete_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if assignment.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your assignment")
    db.delete(assignment)
    db.commit()
    return {"message": "Assignment deleted"}


# ── Assignment window enforcement helper (called from validation_routes) ─────

def check_assignment_window(question_id: int, user_id: int, db: Session) -> None:
    """
    Raise HTTP 403 if the question belongs to an assignment whose window is
    closed for this student.  Questions not in any assignment are always open.
    """
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # Find assignments that contain this question and are scoped to classes
    # the student belongs to.
    memberships = db.query(ClassMember).filter(
        ClassMember.student_id == user_id
    ).all()
    class_ids = [m.class_id for m in memberships]
    if not class_ids:
        return   # student not in any class — no restriction

    aq_rows = (
        db.query(AssignmentQuestion)
        .join(Assignment, Assignment.id == AssignmentQuestion.assignment_id)
        .filter(
            AssignmentQuestion.question_id == question_id,
            Assignment.class_id.in_(class_ids),
        )
        .all()
    )
    if not aq_rows:
        return   # question not in any assignment for this student

    # Check each relevant assignment — allow if at least one is open
    for aq in aq_rows:
        a = aq.assignment
        start = a.start_date
        due   = a.due_date

        if start and now < start:
            continue   # not yet open

        if due and now > due:
            if a.allow_late:
                return   # late but allowed
            continue     # closed

        return   # window is open

    # Every assignment containing this question is closed/not-yet-open
    raise HTTPException(
        status_code=403,
        detail="assignment_window_closed",
    )


# ── Question window status (used by SolvePage) ───────────────────────────────

@router.get("/questions/{question_id}/window-status")
def get_question_window_status(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """
    Returns whether a student can currently attempt this question.
    Teachers always get status=open.
    Students not in any class also get status=open (free question bank).
    Students in a class where the question is assigned get the assignment window status.
    """
    if current_user.role == "teacher":
        return {"status": "open", "reason": None}

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    memberships = db.query(ClassMember).filter(
        ClassMember.student_id == current_user.id
    ).all()
    class_ids = [m.class_id for m in memberships]

    if not class_ids:
        return {"status": "open", "reason": None}

    aq_rows = (
        db.query(AssignmentQuestion)
        .join(Assignment, Assignment.id == AssignmentQuestion.assignment_id)
        .filter(
            AssignmentQuestion.question_id == question_id,
            Assignment.class_id.in_(class_ids),
        )
        .all()
    )

    if not aq_rows:
        return {"status": "open", "reason": None}

    # Check each assignment that contains this question
    best_status = "closed"
    upcoming_opens_at = None
    closed_due_at = None

    for aq in aq_rows:
        a = aq.assignment
        start = a.start_date
        due   = a.due_date

        if start and now < start:
            best_status = "upcoming" if best_status == "closed" else best_status
            upcoming_opens_at = a.start_date.isoformat() if a.start_date else None
            continue

        if due and now > due:
            if a.allow_late:
                return {"status": "open", "reason": None}
            closed_due_at = a.due_date.isoformat() if a.due_date else None
            continue

        # Window is open
        return {
            "status": "open",
            "reason": None,
            "due_date": a.due_date.isoformat() if a.due_date else None,
            "assignment_title": a.title,
        }

    # No open window found
    if best_status == "upcoming":
        return {
            "status": "upcoming",
            "reason": "This question is part of an assignment that hasn't opened yet.",
            "opens_at": upcoming_opens_at,
        }

    return {
        "status": "closed",
        "reason": "The assignment deadline has passed. No more submissions are accepted.",
        "closed_at": closed_due_at,
    }


# ── Solution Unlock Requests ──────────────────────────────────────────────────

from models import SolutionUnlockRequest


class UnlockRequestCreate(BaseModel):
    note: Optional[str] = None


@router.post("/questions/{question_id}/request-unlock")
def request_solution_unlock(
    question_id: int,
    req: UnlockRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Student requests the teacher to unlock the solution for a question."""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can request unlocks")

    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    # Check if request already exists
    existing = db.query(SolutionUnlockRequest).filter(
        SolutionUnlockRequest.student_id  == current_user.id,
        SolutionUnlockRequest.question_id == question_id,
    ).first()

    if existing:
        if existing.status == "approved":
            return {"message": "Already approved", "request": _ser_unlock(existing)}
        if existing.status == "pending":
            return {"message": "Request already pending", "request": _ser_unlock(existing)}
        # dismissed — allow re-request by updating
        existing.status      = "pending"
        existing.note        = req.note
        existing.resolved_at = None
        db.commit()
        db.refresh(existing)
        return {"message": "Request re-submitted", "request": _ser_unlock(existing)}

    unlock_req = SolutionUnlockRequest(
        student_id  = current_user.id,
        question_id = question_id,
        note        = req.note,
        status      = "pending",
    )
    db.add(unlock_req)
    db.commit()
    db.refresh(unlock_req)
    return {"message": "Request submitted", "request": _ser_unlock(unlock_req)}


@router.get("/questions/{question_id}/unlock-status")
def get_unlock_status(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Student checks the current unlock request status for a question."""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Students only")

    req = db.query(SolutionUnlockRequest).filter(
        SolutionUnlockRequest.student_id  == current_user.id,
        SolutionUnlockRequest.question_id == question_id,
    ).first()

    if not req:
        return {"status": None}
    return {"status": req.status, "request": _ser_unlock(req)}


@router.get("/dashboard/unlock-requests")
def list_unlock_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher lists all pending (and recent) unlock requests."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Teachers only")

    requests = (
        db.query(SolutionUnlockRequest)
        .order_by(
            # pending first, then by recency
            SolutionUnlockRequest.status.asc(),
            SolutionUnlockRequest.created_at.desc(),
        )
        .all()
    )

    return {
        "requests": [_ser_unlock(r) for r in requests],
        "pending_count": sum(1 for r in requests if r.status == "pending"),
    }


class UnlockDecision(BaseModel):
    action: str   # "approve" or "dismiss"


@router.patch("/unlock-requests/{request_id}")
def decide_unlock_request(
    request_id: int,
    body: UnlockDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """Teacher approves or dismisses a solution unlock request."""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Teachers only")

    if body.action not in ("approve", "dismiss"):
        raise HTTPException(status_code=400, detail="action must be 'approve' or 'dismiss'")

    req = db.query(SolutionUnlockRequest).filter(
        SolutionUnlockRequest.id == request_id
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")

    req.status      = "approved" if body.action == "approve" else "dismissed"
    req.resolved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(req)
    return {"message": f"Request {req.status}", "request": _ser_unlock(req)}


def _ser_unlock(r: SolutionUnlockRequest) -> dict:
    """Serialise a SolutionUnlockRequest to a dict."""
    return {
        "id":           r.id,
        "student_id":   r.student_id,
        "student_name": r.student.username if r.student else "Unknown",
        "question_id":  r.question_id,
        "question_title": r.question.title if r.question else "Unknown",
        "note":         r.note,
        "status":       r.status,
        "created_at":   r.created_at.isoformat() if r.created_at else None,
        "resolved_at":  r.resolved_at.isoformat() if r.resolved_at else None,
    }


# ── Assignment Leaderboard ────────────────────────────────────────────────────

@router.get("/assignments/{assignment_id}/leaderboard")
def get_assignment_leaderboard(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_resolve_user),
):
    """
    Return a ranked leaderboard for an assignment.
    Only available when the assignment has leaderboard_enabled = True.
    Rankings: highest score first, then fastest time (lowest time_taken).
    Students see the top 10 + their own rank.
    Teachers see the full list.
    """
    assignment = (
        db.query(Assignment)
        .options(joinedload(Assignment.questions)
                 .joinedload(AssignmentQuestion.question))
        .filter(Assignment.id == assignment_id)
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    # Access check
    if current_user.role == "teacher":
        if assignment.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not your assignment")
    else:
        is_member = db.query(ClassMember).filter(
            ClassMember.class_id   == assignment.class_id,
            ClassMember.student_id == current_user.id,
        ).first()
        if not is_member:
            raise HTTPException(status_code=403, detail="Not in this class")

    if not assignment.leaderboard_enabled and current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Leaderboard is not enabled for this assignment")

    # Collect question IDs in this assignment
    question_ids = [aq.question_id for aq in assignment.questions]
    if not question_ids:
        return {"leaderboard": [], "my_rank": None, "total_participants": 0}

    # For each student in the class, aggregate their best scores across all assignment questions
    members = db.query(ClassMember).filter(ClassMember.class_id == assignment.class_id).all()
    student_ids = [m.student_id for m in members]

    rows = []
    for sid in student_ids:
        student = db.query(User).filter(User.id == sid).first()
        if not student:
            continue

        # Best submission per question
        total_score = 0.0
        total_time  = 0
        questions_attempted = 0
        questions_correct   = 0

        for qid in question_ids:
            best = (
                db.query(Submission)
                .filter(Submission.user_id == sid, Submission.question_id == qid)
                .filter(Submission.verdict.is_(None) | (Submission.verdict != "Needs Review"))
                .order_by(Submission.score.desc(), Submission.time_taken.asc())
                .first()
            )
            if best:
                total_score += best.score
                total_time  += best.time_taken or 0
                questions_attempted += 1
                if best.is_correct:
                    questions_correct += 1

        if questions_attempted == 0:
            continue

        avg_score = round(total_score / len(question_ids), 1)
        rows.append({
            "student_id":          sid,
            "username":            student.username,
            "avg_score":           avg_score,
            "total_time":          total_time,
            "questions_attempted": questions_attempted,
            "questions_correct":   questions_correct,
            "total_questions":     len(question_ids),
        })

    # Sort: highest avg_score first, then lowest total_time
    rows.sort(key=lambda r: (-r["avg_score"], r["total_time"]))

    # Add rank
    for i, row in enumerate(rows):
        row["rank"] = i + 1

    # Find current student's rank
    my_rank = None
    if current_user.role == "student":
        for row in rows:
            if row["student_id"] == current_user.id:
                my_rank = row["rank"]
                break

    # Students see top 10 only (plus their own row if outside top 10)
    visible = rows if current_user.role == "teacher" else rows[:10]
    if current_user.role == "student" and my_rank and my_rank > 10:
        my_row = next((r for r in rows if r["student_id"] == current_user.id), None)
        if my_row:
            visible = visible + [my_row]

    return {
        "assignment_id":    assignment_id,
        "assignment_title": assignment.title,
        "leaderboard":      visible,
        "my_rank":          my_rank,
        "total_participants": len(rows),
    }
