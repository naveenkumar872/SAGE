"""
update_students.py
==================
1. Shows current students in TiDB
2. Replaces student username+email with the 30 real students
3. Deletes any extra student rows beyond the 30
4. Teachers are untouched
"""

import pymysql

TIDB = pymysql.connect(
    host="gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
    port=4000,
    user="4Lzd6bkp6zgP1z9.root",
    password="k5RhncvfwTcjOhNP",
    database="sage",
    charset="utf8mb4",
    autocommit=False,
)
cur = TIDB.cursor()

# ── Real students — name + email ──────────────────────────────────────────────
STUDENTS = [
    ("ARAVINDHA_JOTHIVEL",  "btechaids2510459@smvec.ac.in"),
    ("FATHIMA",              "btechaids2510815@smvec.ac.in"),
    ("GAYATHREE_S",          "btechaids2511727@smvec.ac.in"),
    ("KARUNYA_B",            "btechaids2511968@smvec.ac.in"),
    ("KAVIPRIYA_A",          "btechaids2511386@smvec.ac.in"),
    ("KEERTHIGA_R",          "btechaids2512090@smvec.ac.in"),
    ("SHYAM_K",              "btechaids2510367@smvec.ac.in"),
    ("BHARATHPRAVEEN_R",     "btechaids2510737@smvec.ac.in"),
    ("NANDAKUMAR_K",         "btechaids2570200@smvec.ac.in"),
    ("NARESH_CUMAR_K",       "btechaids2511469@smvec.ac.in"),
    ("NISHANTH_R",           "btechaids2511561@smvec.ac.in"),
    ("NITHISHA_PJ",          "btechaids2512043@smvec.ac.in"),
    ("NITHIYARASU_R",        "btechaids2510434@smvec.ac.in"),
    ("SHIVASAKTHI_N",        "btechaids2512077@smvec.ac.in"),
    ("ARUN_KUMAR_N",         "btechaids2511610@smvec.ac.in"),
    ("DINESH_R",             "btechaids2511596@smvec.ac.in"),
    ("GOPINAATH",            "btechaids2512000@smvec.ac.in"),
    ("GURUPRASATH_T",        "btechaids2511789@smvec.ac.in"),
    ("HARIHARAN",            "btechaids2511249@smvec.ac.in"),
    ("HARIPRASAD",           "btechaids2511993@smvec.ac.in"),
    ("PRITIKA_D",            "btechaids2512060@smvec.ac.in"),
    ("PRIYADHARSHNI_M",      "btechaids2510433@smvec.ac.in"),
    ("PURANTHARAN_R",        "btechaids2570143@smvec.ac.in"),
    ("RESHMA_SK",            "btechaids2512050@smvec.ac.in"),
    ("HARIKARTHIK_V",        "btechaids2511482@smvec.ac.in"),
    ("HARISH_M",             "btechaids2510508@smvec.ac.in"),
    ("MOHAMMED_HASIM_H",     "btechaids2511163@smvec.ac.in"),
    ("PRAVEEN_KUMAR_S",      "btechaids2511787@smvec.ac.in"),
    ("PRAVEEN_M",            "btechaids2511387@smvec.ac.in"),
    ("SRINITH_S",            "btechaids2512254@smvec.ac.in"),
]

# ── Step 1: Show current students ─────────────────────────────────────────────
cur.execute("SELECT id, username, email FROM users WHERE role = 'student' ORDER BY id")
current_students = cur.fetchall()
print(f"Current students in TiDB: {len(current_students)}")
print(f"Real students to set:     {len(STUDENTS)}\n")

student_ids = [row[0] for row in current_students]

# ── Step 2: Update existing student rows with real data ───────────────────────
print("Updating students...")
updated = 0
for i, (username, email) in enumerate(STUDENTS):
    if i < len(student_ids):
        sid = student_ids[i]
        cur.execute(
            "UPDATE users SET username = %s, email = %s WHERE id = %s",
            (username, email, sid)
        )
        print(f"  [{i+1:2}] id={sid} → {username} / {email}")
        updated += 1

TIDB.commit()
print(f"\nUpdated {updated} students.")

# ── Step 3: Delete extra student rows beyond the 30 ──────────────────────────
extra_ids = student_ids[len(STUDENTS):]
if extra_ids:
    print(f"\nDeleting {len(extra_ids)} extra student rows: ids {extra_ids}")
    # Disable FK checks so linked rows can be cleaned up
    cur.execute("SET FOREIGN_KEY_CHECKS = 0")
    for sid in extra_ids:
        # Delete linked data first
        cur.execute("DELETE FROM step_logs WHERE submission_id IN (SELECT id FROM submissions WHERE user_id = %s)", (sid,))
        cur.execute("DELETE FROM submissions WHERE user_id = %s", (sid,))
        cur.execute("DELETE FROM class_members WHERE student_id = %s", (sid,))
        cur.execute("DELETE FROM solution_unlock_requests WHERE student_id = %s", (sid,))
        cur.execute("DELETE FROM users WHERE id = %s AND role = 'student'", (sid,))
        print(f"  Deleted student id={sid}")
    cur.execute("SET FOREIGN_KEY_CHECKS = 1")
    TIDB.commit()
else:
    print("\nNo extra students to delete.")

# ── Step 4: Verify ────────────────────────────────────────────────────────────
print("\n--- FINAL STUDENT LIST ---")
cur.execute("SELECT id, username, email FROM users WHERE role = 'student' ORDER BY id")
final = cur.fetchall()
print(f"{'#':<4} {'ID':<6} {'Username':<25} {'Email'}")
print("-" * 75)
for i, (sid, uname, email) in enumerate(final, 1):
    print(f"{i:<4} {sid:<6} {uname:<25} {email}")

cur.execute("SELECT COUNT(*) FROM users WHERE role = 'teacher'")
teacher_count = cur.fetchone()[0]
print(f"\nTeachers untouched: {teacher_count}")
print(f"Students now:       {len(final)}")

TIDB.close()
print("\n[DONE]")
