"""SQLite 连接与建表。四表：students / leaves / notices / kb_meta。"""
from __future__ import annotations

import sqlite3

from .config import ROOT, settings


def get_conn() -> sqlite3.Connection:
    path = settings.path("db_path")
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    schema = ROOT / "db" / "schema.sql"
    conn = get_conn()
    try:
        conn.executescript(schema.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def table_counts() -> dict[str, int]:
    conn = get_conn()
    try:
        return {
            t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("students", "leaves", "notices", "kb_meta")
        }
    finally:
        conn.close()
