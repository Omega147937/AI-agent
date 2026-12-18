"""pytest：契约 v1.1 关键断言。"""
import io
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402

client = TestClient(app)
DATA = ROOT / "data"


def test_health():
    b = client.get("/health").json()
    assert b["status"] == "ok"
    assert set(("version", "time", "kb", "model", "request_id")) <= b.keys()


def test_stats_default_caliber():
    with (DATA / "attendance_fake.xlsx").open("rb") as f:
        b = client.post("/stats", files={"file": ("a.xlsx", f)}).json()
    assert b["caliber"]["id"] == "attendance_week"
    assert all(isinstance(c, dict) for c in b["columns"])
    assert b["request_id"]


def test_all_calibers():
    for cal in ("attendance_week", "attendance_by_class", "by_college_class", "by_class", "by_college"):
        src = DATA / ("students_fake.xlsx" if cal.startswith("by_") else "attendance_fake.xlsx")
        with src.open("rb") as f:
            b = client.post("/stats", files={"file": (src.name, f)}, data={"caliber": cal}).json()
        assert b.get("rows", 0) > 0, cal


def test_doc_warnings_and_download():
    b = client.post("/doc", json={
        "template": "notice",
        "fields": {"title": "T", "audience": "A", "points": ["x"]},
    }).json()
    assert any(w["field"] == "deadline" for w in b["warnings"])
    r = client.get(b["file"]["download_url"])
    assert r.status_code == 200


def test_errors():
    assert client.post("/stats", files={"file": ("e.xlsx", io.BytesIO(b""))}).json()["code"] == "EMPTY_FILE"
    assert client.post("/stats", files={"file": ("e.txt", io.BytesIO(b"x"))}).json()["code"] == "BAD_FILE_TYPE"
