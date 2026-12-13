"""契约规范数据：mock/*.json 与 contract_stub 的唯一数据源。

只放假数据（数据红线 D1.2）。改字段先改 docs/接口契约.md。
"""
from __future__ import annotations

import random
import string
from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=8))
VERSION = "0.1.0"


def now_iso() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def new_request_id() -> str:
    stamp = datetime.now(TZ).strftime("%Y%m%d_%H%M%S")
    tail = "".join(random.choices(string.hexdigits.lower()[:16], k=4))
    return f"req_{stamp}_{tail}"


def error(code: str, message: str, detail: dict | None = None) -> dict:
    body = {"code": code, "message": message, "request_id": new_request_id()}
    if detail is not None:
        body["detail"] = detail
    return body


# ---------------------------------------------------------------- 统一错误体

ERR_EMPTY_FILE = lambda: error("EMPTY_FILE", "上传的文件是空的")  # noqa: E731
ERR_BAD_FILE_TYPE = lambda: error(  # noqa: E731
    "BAD_FILE_TYPE", "只支持 .xlsx / .xls / .csv", {"allowed": [".xlsx", ".xls", ".csv"]}
)
ERR_FILE_TOO_LARGE = lambda: error(  # noqa: E731
    "FILE_TOO_LARGE", "文件超过 10 MB", {"max_mb": 10}
)
ERR_MISSING_COLUMN = lambda missing: error(  # noqa: E731
    "MISSING_COLUMN", "缺少必需列：" + "、".join(missing), {"missing": missing}
)
ERR_UNKNOWN_CALIBER = lambda: error(  # noqa: E731
    "UNKNOWN_CALIBER",
    "统计口径不存在",
    {"allowed": ["by_college_class", "by_class", "by_college"]},
)
ERR_UNKNOWN_TEMPLATE = lambda: error(  # noqa: E731
    "UNKNOWN_TEMPLATE", "模板不存在", {"allowed": ["notice", "minutes"]}
)
ERR_VALIDATION = lambda reason, message: error(  # noqa: E731
    "VALIDATION_ERROR", message, {"reason": reason}
)
ERR_NO_KB = lambda: error("NO_KNOWLEDGE_BASE", "知识库未初始化")  # noqa: E731
ERR_MODEL_TIMEOUT = lambda: error("MODEL_TIMEOUT", "模型超过 60s 未返回", {"retryable": True})  # noqa: E731
ERR_MODEL_ERROR = lambda: error("MODEL_ERROR", "模型返回异常", {"retryable": True})  # noqa: E731
ERR_NOT_FOUND = lambda path: error("NOT_FOUND", f"路径不存在：{path}", {"path": path})  # noqa: E731
ERR_INTERNAL = lambda: error("INTERNAL_ERROR", "服务内部错误")  # noqa: E731


# ---------------------------------------------------------------- GET /health

def health() -> dict:
    return {
        "status": "ok",
        "version": VERSION,
        "time": now_iso(),
        "kb": {"ready": True, "chunks": 128},
        "model": "deepseek-chat",
        "request_id": new_request_id(),
    }


# ---------------------------------------------------------------- POST /stats

CALIBERS: dict[str, dict] = {
    "by_college_class": {
        "id": "by_college_class",
        "name": "按学院+班级",
        "description": "按学院、班级分组，统计学生人数、平均分、缺考人数",
        "rules": [
            "人数 = 学号去重计数",
            "平均分 = 成绩均值，缺考不计入分母",
            "缺考 = 成绩为空或值为“缺考”",
        ],
    },
    "by_class": {
        "id": "by_class",
        "name": "按班级",
        "description": "按班级分组，统计学生人数、平均分、缺考人数",
        "rules": ["人数 = 学号去重计数", "平均分 = 成绩均值，缺考不计入分母"],
    },
    "by_college": {
        "id": "by_college",
        "name": "按学院",
        "description": "按学院分组，统计学生人数、平均分、缺考人数",
        "rules": ["人数 = 学号去重计数", "平均分 = 成绩均值，缺考不计入分母"],
    },
}

STATS_COLUMNS = [
    {"key": "college", "title": "学院", "type": "string"},
    {"key": "class_name", "title": "班级", "type": "string"},
    {"key": "count", "title": "人数", "type": "integer"},
    {"key": "avg_score", "title": "平均分", "type": "number"},
    {"key": "absent", "title": "缺考", "type": "integer"},
]

STATS_TABLE = [
    {"college": "计算机学院", "class_name": "2601", "count": 42, "avg_score": 78.4, "absent": 2},
    {"college": "计算机学院", "class_name": "2602", "count": 40, "avg_score": 81.2, "absent": 0},
    {"college": "计算机学院", "class_name": "2603", "count": 38, "avg_score": 74.9, "absent": 3},
    {"college": "人工智能学院", "class_name": "2601", "count": 45, "avg_score": 83.6, "absent": 1},
    {"college": "人工智能学院", "class_name": "2602", "count": 44, "avg_score": 80.1, "absent": 0},
]


def stats(caliber_id: str = "by_college_class", rows: list | None = None) -> dict:
    cal = dict(CALIBERS.get(caliber_id, CALIBERS["by_college_class"]))
    cal["generated_at"] = now_iso()
    table = rows if rows is not None else STATS_TABLE
    return {
        "table": table,
        "columns": STATS_COLUMNS,
        "caliber": cal,
        "rows": len(table),
        "warnings": [
            {"level": "warn", "message": "3 行缺少成绩，已按缺考计入 absent，未计入平均分"}
        ],
        "took_ms": 340,
        "request_id": new_request_id(),
    }


# ---------------------------------------------------------------- POST /doc

DOC_TEMPLATES = ["notice", "minutes"]


def doc(template: str = "notice", fields: dict | None = None) -> dict:
    fields = fields or {
        "title": "关于做好元旦假期学生安全工作的通知",
        "audience": "全体本科生",
        "deadline": "",
        "points": ["离校登记", "留校住宿申请", "返校时间"],
        "issuer": "计算机学院学生工作办公室",
    }
    title = fields.get("title", "")
    audience = fields.get("audience", "")
    points = fields.get("points") or []
    draft_lines = [title, "", f"{audience}：", "", "现将有关事项通知如下："]
    for i, p in enumerate(points, 1):
        draft_lines.append(f"{i}. {p}。")
    if fields.get("deadline"):
        draft_lines += ["", f"截止时间：{fields['deadline']}。"]
    else:
        draft_lines += ["", "截止时间：________（请补充）。"]
    draft_lines += ["", fields.get("issuer", "")]

    warnings = []
    if not fields.get("deadline"):
        warnings.append(
            {"field": "deadline", "level": "warn", "message": "未填截止时间，草稿中留空，请补"}
        )
    return {
        "draft": "\n".join(draft_lines),
        "template": template,
        "warnings": warnings,
        "file": {
            "name": f"通知-{title}.docx" if title else "通知-未命名.docx",
            "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "size": 18432,
            "download_url": "/doc/download/8f2c1b7e",
        },
        "took_ms": 120,
        "request_id": new_request_id(),
    }


# ---------------------------------------------------------------- /kb/search

KB_RESULTS = [
    {
        "id": "kb_0007_c2",
        "content": "学生请假三天以上（含三天）须经学院党委副书记审批，报学生工作处备案。",
        "source": "武汉理工大学学生请假管理办法（2025 修订）",
        "dept": "学工处",
        "date": "2025-09-01",
        "score": 0.83,
    },
    {
        "id": "kb_0007_c3",
        "content": "请假一天以内由辅导员审批；一天以上三天以内由学院学生工作办公室审批。",
        "source": "武汉理工大学学生请假管理办法（2025 修订）",
        "dept": "学工处",
        "date": "2025-09-01",
        "score": 0.79,
    },
    {
        "id": "kb_0012_c1",
        "content": "因病请假须附二级甲等以上医院证明；事假须说明具体事由并由家长确认。",
        "source": "本科生日常管理规定（2024）",
        "dept": "学工处",
        "date": "2024-03-15",
        "score": 0.68,
    },
    {
        "id": "kb_0021_c4",
        "content": "请假到期未销假的，按缺勤处理并在周报中列明。",
        "source": "辅导员工作手册（内部）",
        "dept": "学工处",
        "date": "2025-02-20",
        "score": 0.61,
    },
    {
        "id": "kb_0003_c1",
        "content": "研究生请假参照本办法执行，导师为第一责任人。",
        "source": "研究生学籍管理规定（2024）",
        "dept": "研究生院",
        "date": "2024-09-01",
        "score": 0.55,
    },
]


def kb_search(query: str, top_k: int = 5, filters: dict | None = None) -> dict:
    results = KB_RESULTS
    if filters and filters.get("dept"):
        results = [r for r in results if r["dept"] == filters["dept"]]
    return {
        "results": results[:top_k],
        "took_ms": 210,
        "request_id": new_request_id(),
    }


# ---------------------------------------------------------------- POST /ask

def ask(question: str, top_k: int = 5, filters: dict | None = None) -> dict:
    hits = kb_search(question, top_k, filters)["results"]
    if not hits:
        return ask_refused()
    top = hits[0]
    return {
        "answer": (
            "请假三天以上（含三天）需经学院党委副书记审批，并报学生工作处备案。\n"
            f"依据：《{top['source']}》"
        ),
        "sources": [
            {
                "id": top["id"],
                "source": top["source"],
                "excerpt": top["content"],
                "date": top["date"],
                "score": top["score"],
            }
        ],
        "refused": False,
        "reason": None,
        "took_ms": 1840,
        "model": "deepseek-chat",
        "request_id": new_request_id(),
    }


def ask_refused(reason: str = "no_hit") -> dict:
    return {
        "answer": "未找到相关资料，无法回答。建议咨询学工处或查阅校发文件原文。",
        "sources": [],
        "refused": True,
        "reason": reason,
        "took_ms": 320,
        "model": "deepseek-chat",
        "request_id": new_request_id(),
    }
