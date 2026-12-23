from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="student")  # "student" or "teacher"
    xp = Column(Integer, default=0)
    level = Column(Integer, default=1)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    questions   = relationship("Question",    back_populates="creator")
    submissions = relationship("Submission",  back_populates="user")
    # classes
    taught_classes = relationship("Class",       back_populates="teacher")
    class_memberships = relationship("ClassMember", back_populates="student")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    problem_expr = Column(String(500), nullable=False)  # e.g. "x**2"
    difficulty = Column(String(20), default="medium")  # easy, medium, hard
    subject = Column(String(120), default="Engineering Mathematics")
    topic = Column(String(100), default="Calculus")  # e.g., Matrices, Integral
    unit_name = Column(String(150), default="General Problem Solving")
    concept_tags = Column(Text, default="[]")
    problem_type = Column(String(50), default="integral")  # e.g., integral, matrix, ode
    validation_strategy = Column(String(50), default="integral")
    reference_json = Column(Text, nullable=True)
    analysis_confidence = Column(Float, default=0.0)
    hints = Column(Text, default="[]")  # JSON array of hints
    allow_copy_paste = Column(Boolean, default=True)
    problem_image = Column(Text, nullable=True)  # base64 image of the expression (optional)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    creator = relationship("User", back_populates="questions")
    submissions = relationship("Submission", back_populates="question",
                               cascade="all, delete-orphan")


class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    steps_json = Column(Text, nullable=False)
    is_correct = Column(Boolean, default=False)
    verdict = Column(String(24), nullable=True)
    score = Column(Float, default=0.0)

    # Older installations require non-null score and is_correct columns.
    # Use verdict to distinguish a pending attempt from a graded zero.
    @property
    def reported_score(self):
        return None if self.verdict == "Needs Review" else self.score

    @property
    def reported_correct(self):
        return None if self.verdict == "Needs Review" else self.is_correct

    time_taken = Column(Integer, default=0)
    submitted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    # ── Academic Integrity ──
    integrity_flag   = Column(String(30), nullable=True, default=None)
    flag_reason      = Column(String(300), nullable=True, default=None)
    # ── Re-attempt tracking ──
    attempt_number   = Column(Integer, default=1)   # 1 = first attempt, 2 = retry, etc.

    user = relationship("User", back_populates="submissions")
    question = relationship("Question", back_populates="submissions")
    step_logs = relationship("StepLog", back_populates="submission", cascade="all, delete-orphan")


class StepLog(Base):
    __tablename__ = "step_logs"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), nullable=False)
    step_number = Column(Integer, nullable=False)
    expression = Column(String(500), nullable=False)
    is_valid = Column(Boolean, default=False)
    error_message = Column(String(500), default=None)
    error_type = Column(String(50), nullable=True, default=None)   # e.g. sign_error, wrong_formula

    submission = relationship("Submission", back_populates="step_logs")


# ── Feature 1: Classes & Assignments ──────────────────────────────────────

import random
import string

def _generate_join_code(length: int = 6) -> str:
    """Generate a random uppercase alphanumeric join code."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))


class Class(Base):
    """A teacher-created class (e.g. 'Section A — 2026')."""
    __tablename__ = "classes"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(150), nullable=False)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    join_code  = Column(String(10), unique=True, nullable=False,
                        default=_generate_join_code)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    teacher = relationship("User", back_populates="taught_classes")
    members = relationship("ClassMember", back_populates="cls",
                           cascade="all, delete-orphan")
    assignments = relationship("Assignment", back_populates="cls",
                               cascade="all, delete-orphan")


class ClassMember(Base):
    """Join table linking a student to a class."""
    __tablename__ = "class_members"
    __table_args__ = (UniqueConstraint("class_id", "student_id",
                                       name="uq_class_student"),)

    id         = Column(Integer, primary_key=True, index=True)
    class_id   = Column(Integer, ForeignKey("classes.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"),   nullable=False)
    joined_at  = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    cls     = relationship("Class", back_populates="members")
    student = relationship("User",  back_populates="class_memberships")


class Assignment(Base):
    """A teacher-created assignment scoped to a class with an optional time window."""
    __tablename__ = "assignments"

    id          = Column(Integer, primary_key=True, index=True)
    title       = Column(String(200), nullable=False)
    class_id    = Column(Integer, ForeignKey("classes.id"), nullable=False)
    teacher_id  = Column(Integer, ForeignKey("users.id"),   nullable=False)
    start_date  = Column(DateTime, nullable=True)   # None = open immediately
    due_date    = Column(DateTime, nullable=True)   # None = no deadline
    allow_late  = Column(Boolean, default=False)
    leaderboard_enabled = Column(Boolean, default=False)
    created_at  = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    cls      = relationship("Class", back_populates="assignments")
    teacher  = relationship("User")
    questions = relationship("AssignmentQuestion", back_populates="assignment",
                             cascade="all, delete-orphan",
                             order_by="AssignmentQuestion.order")


class AssignmentQuestion(Base):
    """Ordered list of questions belonging to an assignment."""
    __tablename__ = "assignment_questions"
    __table_args__ = (UniqueConstraint("assignment_id", "question_id",
                                       name="uq_assignment_question"),)

    id            = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"),  nullable=False)
    question_id   = Column(Integer, ForeignKey("questions.id"),    nullable=False)
    order         = Column(Integer, default=0)

    assignment = relationship("Assignment", back_populates="questions")
    question   = relationship("Question")


# ── Feature: Solution Unlock Requests ────────────────────────────────────────

class SolutionUnlockRequest(Base):
    """A student requests a teacher to unlock the solution for a specific question."""
    __tablename__ = "solution_unlock_requests"
    __table_args__ = (
        UniqueConstraint("student_id", "question_id", name="uq_unlock_student_question"),
    )

    id          = Column(Integer, primary_key=True, index=True)
    student_id  = Column(Integer, ForeignKey("users.id"),     nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    note        = Column(String(500), nullable=True)          # student's optional message
    status      = Column(String(20), default="pending")       # pending | approved | dismissed
    created_at  = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    resolved_at = Column(DateTime, nullable=True)

    student  = relationship("User",     foreign_keys=[student_id])
    question = relationship("Question", foreign_keys=[question_id])
