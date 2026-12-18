"""初始化数据库；--with-fake 同时导入假数据（事务）。"""
import argparse
from pathlib import Path

import pandas as pd

import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_conn, init_db, table_counts  # noqa: E402
from app.services.importer import read_table, check_columns  # noqa: E402


def import_roster(conn, df: pd.DataFrame) -> int:
    check_columns(df, "roster")
    df = df.drop_duplicates(subset=["学号"], keep="last")
    n = 0
    conn.execute("BEGIN")
    try:
        for _, r in df.iterrows():
            score = None if pd.isna(r["成绩"]) else float(r["成绩"])
            conn.execute(
                "INSERT OR REPLACE INTO students(student_id,name,college,class_name,score,late_return) VALUES(?,?,?,?,?,?)",
                (str(r["学号"]), str(r["姓名"]), str(r["学院"]), str(r["班级"]),
                 score, int(r["晚归"]) if pd.notna(r["晚归"]) else 0),
            )
            n += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-fake", action="store_true")
    args = ap.parse_args()
    init_db()
    print("schema ok (IF NOT EXISTS：重复执行安全)")
    if args.with_fake:
        path = ROOT / "data" / "students_fake.xlsx"
        if not path.exists():
            raise SystemExit("请先运行 python scripts/gen_fake_data.py")
        df = pd.read_excel(path)
        conn = get_conn()
        try:
            n = import_roster(conn, df)
        finally:
            conn.close()
        print(f"imported students: {n}")
    print("table_counts:", table_counts())


if __name__ == "__main__":
    main()
