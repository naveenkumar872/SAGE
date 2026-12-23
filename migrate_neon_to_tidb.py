"""
migrate_neon_to_tidb.py  — optimised bulk migration
Neon (PostgreSQL) → TiDB (MySQL)
"""

import sys, json
from datetime import datetime, date, timedelta
from decimal import Decimal

NEON_URL = "postgresql://neondb_owner:npg_fcnJFl1EMI9d@ep-nameless-bonus-amc5jusn-pooler.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require"
TIDB_URL = "mysql+pymysql://4Lzd6bkp6zgP1z9.root:k5RhncvfwTcjOhNP@gateway01.ap-southeast-1.prod.aws.tidbcloud.com:4000/sage"

TABLE_ORDER = [
    "users", "questions", "submissions", "step_logs",
    "classes", "class_members", "assignments",
    "assignment_questions", "solution_unlock_requests",
]

# ── Installs ──────────────────────────────────────────────────────────────────
for pkg in ["psycopg2-binary", "pymysql", "sqlalchemy"]:
    try:
        __import__(pkg.replace("-binary", "").replace("-", "_"))
    except ImportError:
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "-q"])

import psycopg2
import pymysql

def convert(val):
    if val is None:
        return None
    if isinstance(val, bool):
        return 1 if val else 0
    if isinstance(val, (datetime, date)):
        return str(val)[:19]
    if isinstance(val, timedelta):
        return int(val.total_seconds())
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (dict, list)):
        return json.dumps(val, default=str)
    return val

# ── Connect Neon ──────────────────────────────────────────────────────────────
print("Connecting to Neon...")
pg  = psycopg2.connect(NEON_URL)
cur = pg.cursor()
print("[OK] Neon connected.\n")

# ── Connect TiDB directly via pymysql (fastest) ───────────────────────────────
print("Connecting to TiDB...")
db = pymysql.connect(
    host="gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
    port=4000,
    user="4Lzd6bkp6zgP1z9.root",
    password="k5RhncvfwTcjOhNP",
    database="sage",
    charset="utf8mb4",
    connect_timeout=30,
    read_timeout=120,
    write_timeout=120,
    autocommit=False,
)
mc = db.cursor()
mc.execute("SET FOREIGN_KEY_CHECKS = 0")
mc.execute("SET SESSION net_write_timeout = 300")
mc.execute("SET SESSION net_read_timeout  = 300")
db.commit()
print("[OK] TiDB connected.\n")

# ── Get TiDB columns per table ────────────────────────────────────────────────
def tidb_cols(table):
    mc.execute(f"SHOW COLUMNS FROM `{table}`")
    return {r[0] for r in mc.fetchall()}

# ── Migration ─────────────────────────────────────────────────────────────────
print(f"{'Table':<35} {'Neon':>6} {'Inserted':>9} {'Errors':>7}")
print("-" * 60)

results = {}
BATCH = 50   # small batch → avoids packet-too-large and timeouts

for table in TABLE_ORDER:
    try:
        cur.execute(f'SELECT * FROM "{table}"')
    except Exception as e:
        pg.rollback()
        print(f"  {table:<33} [SKIP — {e}]")
        continue

    cols   = [d[0] for d in cur.description]
    rows   = cur.fetchall()
    neon_n = len(rows)

    if neon_n == 0:
        print(f"  {table:<33} {'0':>6} {'0':>9}")
        results[table] = (0, 0, 0)
        continue

    # Only keep columns that exist in TiDB
    tc       = tidb_cols(table)
    vi       = [i for i, c in enumerate(cols) if c in tc]
    vcols    = [cols[i] for i in vi]
    col_str  = ", ".join(f"`{c}`" for c in vcols)
    ph_str   = ", ".join(["%s"] * len(vcols))
    sql      = f"INSERT IGNORE INTO `{table}` ({col_str}) VALUES ({ph_str})"

    # Clear existing
    mc.execute(f"DELETE FROM `{table}`")
    db.commit()

    inserted = 0
    errors   = 0

    for start in range(0, neon_n, BATCH):
        batch_rows = rows[start : start + BATCH]
        batch_vals = [tuple(convert(r[i]) for i in vi) for r in batch_rows]
        try:
            mc.executemany(sql, batch_vals)
            db.commit()
            inserted += mc.rowcount if mc.rowcount >= 0 else len(batch_vals)
        except Exception as be:
            db.rollback()
            # row-by-row fallback
            for vals in batch_vals:
                try:
                    mc.execute(sql, vals)
                    db.commit()
                    inserted += 1
                except Exception:
                    db.rollback()
                    errors += 1

    results[table] = (neon_n, inserted, errors)
    print(f"  {table:<33} {neon_n:>6} {inserted:>9} {errors:>7}")

# ── Re-enable FK checks ───────────────────────────────────────────────────────
mc.execute("SET FOREIGN_KEY_CHECKS = 1")
db.commit()

# ── Verification ──────────────────────────────────────────────────────────────
print("\n--- FINAL VERIFICATION ---")
print(f"  {'Table':<33} {'Neon':>6} {'TiDB':>6}   Status")
print("  " + "-" * 55)
for table in TABLE_ORDER:
    mc.execute(f"SELECT COUNT(*) FROM `{table}`")
    tidb_n  = mc.fetchone()[0]
    neon_n  = results.get(table, (0,))[0]
    status  = "OK" if tidb_n == neon_n else "MISMATCH"
    print(f"  {table:<33} {neon_n:>6} {tidb_n:>6}   {status}")

db.close()
pg.close()
print("\n[DONE] Migration complete.")
