from sqlalchemy import create_engine, text

TIDB_URL = "mysql+pymysql://4Lzd6bkp6zgP1z9.root:k5RhncvfwTcjOhNP@gateway01.ap-southeast-1.prod.aws.tidbcloud.com:4000/sage"
engine = create_engine(TIDB_URL, pool_pre_ping=True)

with engine.connect() as conn:
    tables = [row[0] for row in conn.execute(text("SHOW TABLES"))]
    print(f"{'Table':<35} {'Rows':>6}")
    print("-" * 43)
    for t in sorted(tables):
        count = conn.execute(text(f"SELECT COUNT(*) FROM `{t}`")).scalar()
        print(f"{t:<35} {count:>6}")
