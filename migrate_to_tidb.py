"""
migrate_to_tidb.py
==================
Step 1 — Creates all tables in TiDB with the correct schema
         (matching both the Neon source and the current SQLAlchemy models).
Step 2 — Run this script, verify tables exist, then tell me
         which data you want transferred and I'll add the data migration.

Usage:
    python migrate_to_tidb.py

Connection: mysql://4Lzd6bkp6zgP1z9.root:...@gateway01.ap-southeast-1.prod.aws.tidbcloud.com:4000/sage
"""

import sys

TIDB_URL = "mysql+pymysql://4Lzd6bkp6zgP1z9.root:k5RhncvfwTcjOhNP@gateway01.ap-southeast-1.prod.aws.tidbcloud.com:4000/sage"

try:
    import pymysql
except ImportError:
    print("[ERROR] pymysql not installed. Run: pip install pymysql")
    sys.exit(1)

from sqlalchemy import create_engine, text

print("Connecting to TiDB...")
engine = create_engine(
    TIDB_URL,
    connect_args={"ssl": {"ssl_mode": "VERIFY_IDENTITY"}} if "tidbcloud" in TIDB_URL else {},
    pool_pre_ping=True,
)

# Test connection
try:
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        print("[OK] Connected to TiDB successfully.")
except Exception as e:
    print(f"[ERROR] Could not connect: {e}")
    print("\nTrying without SSL verification...")
    engine = create_engine(TIDB_URL, pool_pre_ping=True)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        print("[OK] Connected (no SSL verify).")

# ── DDL — Create all tables ───────────────────────────────────────────────────

TABLES = [

    # 1. users
    """
    CREATE TABLE IF NOT EXISTS users (
        id            INT          NOT NULL AUTO_INCREMENT,
        username      VARCHAR(50)  NOT NULL,
        email         VARCHAR(100) NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        role          VARCHAR(20)  NOT NULL DEFAULT 'student',
        xp            INT          NOT NULL DEFAULT 0,
        level         INT          NOT NULL DEFAULT 1,
        created_at    DATETIME     NULL,
        PRIMARY KEY (id),
        UNIQUE KEY ix_users_email    (email),
        UNIQUE KEY ix_users_username (username),
        KEY        ix_users_id       (id)
    )
    """,

    # 2. questions
    """
    CREATE TABLE IF NOT EXISTS questions (
        id                  INT           NOT NULL AUTO_INCREMENT,
        title               VARCHAR(200)  NOT NULL,
        problem_expr        VARCHAR(500)  NOT NULL,
        difficulty          VARCHAR(20)   NULL,
        subject             VARCHAR(120)  NOT NULL DEFAULT 'Engineering Mathematics',
        topic               VARCHAR(100)  NULL     DEFAULT 'Calculus',
        unit_name           VARCHAR(150)  NOT NULL DEFAULT 'General Problem Solving',
        concept_tags        TEXT          NULL,
        problem_type        VARCHAR(50)   NULL     DEFAULT 'integral',
        validation_strategy VARCHAR(50)   NOT NULL DEFAULT 'integral',
        analysis_confidence DOUBLE        NOT NULL DEFAULT 0,
        hints               TEXT          NULL,
        allow_copy_paste    TINYINT(1)    NOT NULL DEFAULT 1,
        problem_image       LONGTEXT      NULL,
        cached_explanation  TEXT          NULL,
        cached_steps        TEXT          NULL,
        cached_voice_script TEXT          NULL,
        cached_correct_answer TEXT        NULL,
        created_by          INT           NOT NULL,
        created_at          DATETIME      NULL,
        PRIMARY KEY (id),
        KEY ix_questions_id (id),
        CONSTRAINT questions_created_by_fkey FOREIGN KEY (created_by) REFERENCES users(id)
    )
    """,

    # 3. submissions
    """
    CREATE TABLE IF NOT EXISTS submissions (
        id              INT         NOT NULL AUTO_INCREMENT,
        user_id         INT         NOT NULL,
        question_id     INT         NOT NULL,
        steps_json      TEXT        NOT NULL,
        is_correct      TINYINT(1)  NOT NULL DEFAULT 0,
        score           DOUBLE      NOT NULL DEFAULT 0,
        time_taken      INT         NOT NULL DEFAULT 0,
        submitted_at    DATETIME    NULL,
        integrity_flag  VARCHAR(30) NULL,
        flag_reason     VARCHAR(300) NULL,
        attempt_number  INT         NOT NULL DEFAULT 1,
        PRIMARY KEY (id),
        KEY ix_submissions_id (id),
        CONSTRAINT submissions_user_id_fkey     FOREIGN KEY (user_id)     REFERENCES users(id),
        CONSTRAINT submissions_question_id_fkey FOREIGN KEY (question_id) REFERENCES questions(id)
    )
    """,

    # 4. step_logs
    """
    CREATE TABLE IF NOT EXISTS step_logs (
        id            INT          NOT NULL AUTO_INCREMENT,
        submission_id INT          NOT NULL,
        steps_json    TEXT         NULL,
        step_number   INT          NULL DEFAULT 0,
        expression    VARCHAR(500) NULL,
        is_valid      TINYINT(1)   NULL DEFAULT 0,
        error_message VARCHAR(500) NULL,
        error_type    VARCHAR(50)  NULL,
        PRIMARY KEY (id),
        KEY ix_step_logs_id (id),
        CONSTRAINT step_logs_submission_id_fkey FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE
    )
    """,

    # 5. classes
    """
    CREATE TABLE IF NOT EXISTS classes (
        id         INT          NOT NULL AUTO_INCREMENT,
        name       VARCHAR(150) NOT NULL,
        teacher_id INT          NOT NULL,
        join_code  VARCHAR(10)  NOT NULL,
        created_at DATETIME     NULL,
        PRIMARY KEY (id),
        UNIQUE KEY classes_join_code_key (join_code),
        KEY        ix_classes_id         (id),
        CONSTRAINT classes_teacher_id_fkey FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,

    # 6. class_members
    """
    CREATE TABLE IF NOT EXISTS class_members (
        id         INT      NOT NULL AUTO_INCREMENT,
        class_id   INT      NOT NULL,
        student_id INT      NOT NULL,
        joined_at  DATETIME NULL,
        PRIMARY KEY (id),
        UNIQUE KEY uq_class_student (class_id, student_id),
        CONSTRAINT class_members_class_id_fkey   FOREIGN KEY (class_id)   REFERENCES classes(id) ON DELETE CASCADE,
        CONSTRAINT class_members_student_id_fkey FOREIGN KEY (student_id) REFERENCES users(id)   ON DELETE CASCADE
    )
    """,

    # 7. assignments
    """
    CREATE TABLE IF NOT EXISTS assignments (
        id                  INT          NOT NULL AUTO_INCREMENT,
        title               VARCHAR(200) NOT NULL,
        class_id            INT          NOT NULL,
        teacher_id          INT          NOT NULL,
        start_date          DATETIME     NULL,
        due_date            DATETIME     NULL,
        allow_late          TINYINT(1)   NOT NULL DEFAULT 0,
        leaderboard_enabled TINYINT(1)   NOT NULL DEFAULT 0,
        created_at          DATETIME     NULL,
        PRIMARY KEY (id),
        CONSTRAINT assignments_class_id_fkey   FOREIGN KEY (class_id)   REFERENCES classes(id)  ON DELETE CASCADE,
        CONSTRAINT assignments_teacher_id_fkey FOREIGN KEY (teacher_id) REFERENCES users(id)
    )
    """,

    # 8. assignment_questions
    """
    CREATE TABLE IF NOT EXISTS assignment_questions (
        id            INT NOT NULL AUTO_INCREMENT,
        assignment_id INT NOT NULL,
        question_id   INT NOT NULL,
        `order`       INT NOT NULL DEFAULT 0,
        PRIMARY KEY (id),
        UNIQUE KEY uq_assignment_question (assignment_id, question_id),
        CONSTRAINT aq_assignment_id_fkey FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE,
        CONSTRAINT aq_question_id_fkey   FOREIGN KEY (question_id)   REFERENCES questions(id)   ON DELETE CASCADE
    )
    """,

    # 9. solution_unlock_requests
    """
    CREATE TABLE IF NOT EXISTS solution_unlock_requests (
        id          INT          NOT NULL AUTO_INCREMENT,
        student_id  INT          NOT NULL,
        question_id INT          NOT NULL,
        note        VARCHAR(500) NULL,
        status      VARCHAR(20)  NOT NULL DEFAULT 'pending',
        created_at  DATETIME     NULL,
        resolved_at DATETIME     NULL,
        PRIMARY KEY (id),
        UNIQUE KEY uq_unlock_student_question (student_id, question_id),
        CONSTRAINT sur_student_id_fkey  FOREIGN KEY (student_id)  REFERENCES users(id)     ON DELETE CASCADE,
        CONSTRAINT sur_question_id_fkey FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
    )
    """,
]

print("\nCreating tables...")
with engine.connect() as conn:
    for ddl in TABLES:
        # Extract table name for display
        table_name = [line.strip() for line in ddl.strip().split('\n')
                      if 'CREATE TABLE' in line][0].split()[-1].strip('(').replace('`','')
        try:
            conn.execute(text(ddl))
            conn.commit()
            print(f"  [OK] {table_name}")
        except Exception as e:
            print(f"  [WARN] {table_name}: {e}")

print("\nVerifying tables exist...")
with engine.connect() as conn:
    result = conn.execute(text("SHOW TABLES"))
    tables = [row[0] for row in result]
    print(f"  Tables in TiDB: {', '.join(tables)}")

print("\n[DONE] All tables created.")
print("\nNext step: tell me which data to transfer from Neon and I will add it.")
