"""端到端冒烟：按接口契约 v1.1 逐项验证。全过打印 ALL CHECKS PASSED。"""
import io
import sys
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402

client = TestClient(app)
FAILED = []


def check(name: str, ok: bool) -> None:
    print(("  PASS  " if ok else "  FAIL  ") + name)
    if not ok:
        FAILED.append(name)


def upload(path: Path, caliber: str | None = None) -> dict:
    with path.open("rb") as f:
        files = {"file": (path.name, f, "application/octet-stream")}
        data = {"caliber": caliber} if caliber else {}
        return client.post("/stats", files=files, data=data).json()


def main() -> None:
    data_dir = ROOT / "data"
    roster = data_dir / "students_fake.xlsx"
    attend = data_dir / "attendance_fake.xlsx"
    if not roster.exists() or not attend.exists():
        raise SystemExit("请先运行 python scripts/gen_fake_data.py")

    print("\n[1] /health 契约字段")
    r = client.get("/health")
    b = r.json()
    check("health 200", r.status_code == 200)
    for k in ("status", "version", "time", "kb", "model", "request_id"):
        check(f"health 含 {k}", k in b)

    print("\n[2] /stats 默认口径 attendance_week")
    b = upload(attend)
    check("默认口径 = attendance_week", b.get("caliber", {}).get("id") == "attendance_week")
    for k in ("table", "columns", "caliber", "caliber_text", "rows", "warnings", "took_ms", "request_id"):
        check(f"stats 含 {k}", k in b)
    check("columns 是对象数组", all(isinstance(c, dict) and "key" in c for c in b["columns"]))
    check("columns.key 为中文", all(c["key"] in ("班级", "周次", "请假", "缺勤", "迟到", "备注") for c in b["columns"]))

    print("\n[3] 五个口径全部可用")
    for cal in ("attendance_week", "attendance_by_class", "by_college_class", "by_class", "by_college"):
        b = upload(roster if cal.startswith("by_") else attend, cal)
        check(f"{cal} 200 且 rows>0", b.get("rows", 0) > 0 and "request_id" in b)

    print("\n[4] pandas 核对（by_class 逐组一致）")
    b = upload(roster, "by_class")
    df = pd.read_excel(roster).drop_duplicates(subset=["学号"], keep="last")
    exp = df.groupby("班级").agg(人数=("学号", "count"), 均分=("成绩", "mean")).reset_index()
    api = pd.DataFrame(b["table"])
    got = dict(zip(api["班级"], api["人数"]))
    want = dict(zip(exp["班级"], exp["人数"]))
    check("人数逐组一致", got == want)

    print("\n[5] /doc 草稿 + warnings + 下载")
    r = client.post("/doc", json={
        "template": "notice",
        "fields": {"title": "测试通知", "audience": "全体本科生", "points": ["离校登记"]},
        "format": "docx",
    })
    b = r.json()
    check("doc 200", r.status_code == 200)
    check("doc 含 file 对象", isinstance(b.get("file"), dict) and "download_url" in b["file"])
    check("缺字段进 warnings", any(w.get("field") == "deadline" for w in b["warnings"]))
    if b.get("file"):
        dr = client.get(b["file"]["download_url"])
        check("docx 可下载", dr.status_code == 200 and len(dr.content) > 1000)

    print("\n[6] 统一错误体")
    cases = [
        ("EMPTY_FILE", lambda: client.post("/stats", files={"file": ("e.xlsx", io.BytesIO(b""))})),
        ("BAD_FILE_TYPE", lambda: client.post("/stats", files={"file": ("e.txt", io.BytesIO(b"abc"))})),
        ("UNKNOWN_CALIBER", lambda: client.post(
            "/stats", files={"file": ("a.xlsx", open(attend, "rb"))}, data={"caliber": "no_such"})),
    ]
    for code, fn in cases:
        b = fn().json()
        check(f"{code} -> {b.get('code')}", b.get("code") == code and "request_id" in b)

    print("\n[7] 口径清单")
    b = client.get("/stats/calibers").json()
    check("5 个口径", len(b["calibers"]) == 5 and b["default"] == "attendance_week")

    if FAILED:
        print(f"\n=== {len(FAILED)} CHECKS FAILED: {FAILED} ===")
        sys.exit(1)
    print("\n=== ALL CHECKS PASSED ===")


if __name__ == "__main__":
    main()
