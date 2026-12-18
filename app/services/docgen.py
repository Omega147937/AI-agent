"""材料草稿：通知 / 纪要。缺信息只提示不自动编（数据红线）。"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

from ..config import settings

TEMPLATES = {
    "notice": {
        "name": "通知",
        "required": [
            ("title", "标题"), ("audience", "通知对象"),
            ("deadline", "截止时间"), ("issuer", "发布部门"),
        ],
        "optional": [("points", "事项")],
    },
    "minutes": {
        "name": "纪要",
        "required": [("title", "标题"), ("date", "日期"), ("host", "主持人")],
        "optional": [("attendees", "参会人员"), ("content", "主要内容"), ("decision", "决议")],
    },
}


def _fmt_points(value) -> str:
    if isinstance(value, list):
        return "\n".join(f"{i+1}. {v}" for i, v in enumerate(value))
    return str(value) if value else ""


def build_draft(template: str, fields: dict) -> tuple[str, list[dict]]:
    if template not in TEMPLATES:
        from ..errors import ApiError
        raise ApiError("UNKNOWN_TEMPLATE", detail={"allowed": list(TEMPLATES)})

    t = TEMPLATES[template]
    warnings: list[dict] = []
    vals: dict[str, str] = {}
    for key, label in t["required"] + t["optional"]:
        v = fields.get(key)
        vals[key] = _fmt_points(v).strip()
        if not vals[key]:
            vals[key] = "________（请补充）"
            if (key, label) in t["required"]:
                warnings.append({
                    "field": key, "level": "warn",
                    "message": f"未填{label}，草稿中留空，请补",
                })

    if template == "notice":
        lines = [
            vals["title"], "", f"{vals['audience']}：", "", "现将有关事项通知如下：",
            vals["points"], "", f"截止时间：{vals['deadline']}", "", vals["issuer"],
        ]
    else:
        lines = [
            vals["title"], "", f"时间：{vals['date']}", f"主持人：{vals['host']}",
            f"参会人员：{vals['attendees']}", "", "一、主要内容", vals["content"],
            "", "二、决议", vals["decision"],
        ]
    return "\n".join(lines), warnings


def _set_cjk_font(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(11)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def save_docx(template: str, draft: str) -> dict:
    """生成 docx 到 data/outputs/，返回契约 §4 的 file 对象。"""
    out_dir = settings.path("outputs_dir")
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = Document()
    _set_cjk_font(doc)
    for i, line in enumerate(draft.split("\n")):
        p = doc.add_paragraph(line)
        if i == 0:
            p.runs[0].bold = True
            p.runs[0].font.size = Pt(16)
    fid = uuid.uuid4().hex[:12]
    name = f"{TEMPLATES[template]['name']}-{fid}.docx"
    path = out_dir / name
    doc.save(path)
    return {
        "name": name,
        "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "size": path.stat().st_size,
        "download_url": f"/doc/download/{fid}",
        "_path": str(path),
    }


def find_docx(fid: str) -> Path | None:
    """仅允许 12 位十六进制，防路径穿越。"""
    if not re.fullmatch(r"[0-9a-f]{12}", fid):
        return None
    hits = list(settings.path("outputs_dir").glob(f"*-{fid}.docx"))
    return hits[0] if hits else None
