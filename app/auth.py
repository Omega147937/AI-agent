"""鉴权：v1 匿名可调（契约 §1.4）；v1.1 预留 Bearer token + 角色/带班范围。

通过环境变量 OMEGA_AUTH=1 打开强制鉴权；默认关闭以符合 v1 契约。
"""
from __future__ import annotations

import os

from fastapi import Header, HTTPException

ROLE_PERMISSIONS = {
    "admin": {"stats", "doc", "kb", "ask"},
    "counselor": {"stats", "doc", "kb", "ask"},
    "teacher": {"stats", "kb", "ask"},
    "student": {"kb", "ask"},
}
AUTH_ON = os.getenv("OMEGA_AUTH", "0") == "1"


def require(permission: str):
    def dep(authorization: str | None = Header(default=None)) -> str:
        if not AUTH_ON:
            return "anonymous"
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="缺少 Bearer token")
        token = authorization.split(None, 1)[1]
        role = token.split(":", 1)[0] if ":" in token else token
        if role not in ROLE_PERMISSIONS or permission not in ROLE_PERMISSIONS[role]:
            raise HTTPException(status_code=403, detail="FORBIDDEN")
        return role
    return dep
