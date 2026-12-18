"""审计日志：request_id / 操作人 / 行为，脱敏，不打印姓名/学号/密钥。"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .config import ROOT, settings

SENSITIVE = [
    (re.compile(r"1[3-9]\d{9}"), "<PHONE>"),
    (re.compile(r"\d{17}[\dXx]"), "<ID_NO>"),
    (re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*\S+"), r"\1=<REDACTED>"),
]


def mask(text: str) -> str:
    for pattern, repl in SENSITIVE:
        text = pattern.sub(repl, text)
    return text


class AuditLogger:
    def __init__(self, path: str | None = None):
        p = Path(path or settings.audit_log)
        if not p.is_absolute():
            p = ROOT / p
        p.parent.mkdir(parents=True, exist_ok=True)
        self.path = p

    def log(self, request_id: str, action: str, target: str, result: str,
            detail: str = "", status: int = 200, user: str = "anonymous") -> None:
        rec = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "user": mask(str(user)),
            "action": action,
            "target": mask(str(target))[:200],
            "result": result,
            "status": status,
            "detail": mask(str(detail))[:300],
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


audit_logger = AuditLogger()
