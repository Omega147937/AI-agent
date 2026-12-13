"""契约规范数据：mock/*.json 与 contract_stub 的唯一数据源。

只放假数据（数据红线 D1.2）。改字段先改 docs/接口契约.md。

v1.1 变更（2026-12-13，见 docs/契约v1.1-决议.md）：
- 口径从 3 个扩到 5 个，新增 attendance_week / attendance_by_class，默认 attendance_week
- 新增顶层 caliber_text（一句话中文），给移动端直接显示
- columns[].key 改为中文列名（列来自上传表头，保留原文），title 保留做展示别名
"""
from __future__ import annotations

import random
import string
from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=8))
VERSION = "0.1.1"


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
    "UNKNOWN_CALIBER", "统计口径不存在", {"allowed": list(CALIBERS)}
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


# ---------------------------------------------------------------- 口径（v1.1：5 个）
#
# 两族口径，互不合并：
#   考勤族 attendance_* —— 班级 + 周次，输出 请假 / 缺勤 / 迟到（辅导员周报）
#   名单族 by_*        —— 学院 / 班级，输出 人数 / 平均分 / 缺考（综测、周期性计算）

DEFAULT_CALIBER = "attendance_week"

CALIBERS: dict[str, dict] = {
    "attendance_week": {
        "id": "attendance_week",
        "name": "考勤周报（班级+周次）",
        "description": "按班级和周次汇总考勤，请假、缺勤、迟到分别计数，不合并",
        "rules": [
            "分组键 = 班级 + 周次（ISO 周，如 W4）",
            "请假 / 缺勤 / 迟到分别计数，互不折算",
            "同一学生同一周只计一次，重复记录进 warnings",
        ],
    },
    "attendance_by_class": {
        "id": "attendance_by_class",
        "name": "考勤汇总（按班级）",
        "description": "按班级汇总整段时间的考勤次数",
        "rules": [
            "分组键 = 班级",
            "请假 / 缺勤 / 迟到分别累加",
            "跨周合并，不区分周次",
        ],
    },
    "by_college_class": {
        "id": "by_college_class",
        "name": "名单统计（学院+班级）",
        "description": "按学院、班级分组，统计学生人数、平均分、缺考人数",
        "rules": [
            "人数 = 学号去重计数",
            "平均分 = 成绩均值，缺考不计入分母",
            "缺考 = 成绩为空或值为“缺考”",
        ],
    },
    "by_class": {
        "id": "by_class",
        "name": "名单统计（按班级）",
        "description": "按班级分组，统计人数、平均分、缺考",
        "rules": ["人数 = 学号去重计数", "平均分 = 成绩均值，缺考不计入分母"],
    },
    "by_college": {
        "id": "by_college",
        "name": "名单统计（按学院）",
        "description": "按学院分组，统计人数、平均分、缺考",
        "rules": ["人数 = 学号去重计数", "平均分 = 成绩均值，缺考不计入分母"],
    },
}

# 一句话口径说明：给移动端直接显示（对象给机器，这句话给屏幕）
CALIBER_TEXT: dict[str, str] = {
    "attendance_week": "按「班级 + 周次」汇总，口径：请假、缺勤、迟到分别计数，不合并",
    "attendance_by_class": "按班级汇总，口径：请假、缺勤、迟到分别累加，不区分周次",
    "by_college_class": "按「学院 + 班级」汇总，口径：人数按学号去重，缺考不计入平均分",
    "by_class": "按班级汇总，口径：人数按学号去重，缺考不计入平均分",
    "by_college": "按学院汇总，口径：人数按学号去重，缺考不计入平均分",
}

COL = lambda key, typ="string": {"key": key, "title": key, "type": typ}  # noqa: E731

CALIBER_COLUMNS: dict[str, list] = {
    "attendance_week": [
        COL("班级"), COL("周次"), COL("请假", "integer"),
        COL("缺勤", "integer"), COL("迟到", "integer"), COL("备注"),
    ],
    "attendance_by_class": [
        COL("班级"), COL("请假", "integer"), COL("缺勤", "integer"), COL("迟到", "integer"),
    ],
    "by_college_class": [
        COL("学院"), COL("班级"), COL("人数", "integer"), COL("平均分", "number"), COL("缺考", "integer"),
    ],
    "by_class": [
        COL("班级"), COL("人数", "integer"), COL("平均分", "number"), COL("缺考", "integer"),
    ],
    "by_college": [
        COL("学院"), COL("人数", "integer"), COL("平均分", "number"), COL("缺考", "integer"),
    ],
}

CALIBER_TABLE: dict[str, list] = {
    "attendance_week": [
        {"班级": "计算机类2603", "周次": "W3", "请假": 2, "缺勤": 1, "迟到": 0, "备注": "缺勤 1 人已联系"},
        {"班级": "计算机类2603", "周次": "W4", "请假": 3, "缺勤": 0, "迟到": 1, "备注": "—"},
        {"班级": "计算机类2604", "周次": "W3", "请假": 1, "缺勤": 2, "迟到": 0, "备注": "缺勤 2 人已联系"},
        {"班级": "计算机类2604", "周次": "W4", "请假": 1, "缺勤": 0, "迟到": 2, "备注": "迟到集中在周一"},
        {"班级": "计算机类2605", "周次": "W4", "请假": 2, "缺勤": 0, "迟到": 0, "备注": "—"},
        {"班级": "计算机类2606", "周次": "W3", "请假": 0, "缺勤": 1, "迟到": 1, "备注": "—"},
    ],
    "attendance_by_class": [
        {"班级": "计算机类2603", "请假": 5, "缺勤": 1, "迟到": 1},
        {"班级": "计算机类2604", "请假": 2, "缺勤": 2, "迟到": 2},
        {"班级": "计算机类2605", "请假": 2, "缺勤": 0, "迟到": 0},
        {"班级": "计算机类2606", "请假": 0, "缺勤": 1, "迟到": 1},
    ],
    "by_college_class": [
        {"学院": "计算机学院", "班级": "2601", "人数": 42, "平均分": 78.4, "缺考": 2},
        {"学院": "计算机学院", "班级": "2602", "人数": 40, "平均分": 81.2, "缺考": 0},
        {"学院": "计算机学院", "班级": "2603", "人数": 38, "平均分": 74.9, "缺考": 3},
        {"学院": "人工智能学院", "班级": "2601", "人数": 45, "平均分": 83.6, "缺考": 1},
        {"学院": "人工智能学院", "班级": "2602", "人数": 44, "平均分": 80.1, "缺考": 0},
    ],
    "by_class": [
        {"班级": "2601", "人数": 87, "平均分": 81.1, "缺考": 3},
        {"班级": "2602", "人数": 84, "平均分": 80.7, "缺考": 0},
        {"班级": "2603", "人数": 38, "平均分": 74.9, "缺考": 3},
    ],
    "by_college": [
        {"学院": "计算机学院", "人数": 120, "平均分": 78.2, "缺考": 5},
        {"学院": "人工智能学院", "人数": 89, "平均分": 81.9, "缺考": 1},
    ],
}

CALIBER_WARNINGS: dict[str, list] = {
    "attendance_week": [
        {"level": "warn", "message": "2 个班级的“备注”列为空，已按“—”显示"},
    ],
    "attendance_by_class": [],
    "by_college_class": [
        {"level": "warn", "message": "3 行缺少成绩，已按缺考计入缺考数，未计入平均分"}
    ],
    "by_class": [{"level": "warn", "message": "3 行缺少成绩，已按缺考计入缺考数，未计入平均分"}],
    "by_college": [{"level": "warn", "message": "3 行缺少成绩，已按缺考计入缺考数，未计入平均分"}],
}


def stats(caliber_id: str = DEFAULT_CALIBER, rows: list | None = None) -> dict:
    caliber_id = caliber_id if caliber_id in CALIBERS else DEFAULT_CALIBER
    cal = dict(CALIBERS[caliber_id])
    cal["generated_at"] = now_iso()
    table = rows if rows is not None else CALIBER_TABLE[caliber_id]
    return {
        "table": table,
        "columns": CALIBER_COLUMNS[caliber_id],
        "caliber": cal,
        "caliber_text": CALIBER_TEXT[caliber_id],
        "rows": len(table),
        "warnings": CALIBER_WARNINGS[caliber_id],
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
