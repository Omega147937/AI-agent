"""请求模型。响应结构按契约内联在路由，保证字段一一对应。"""
from typing import Any

from pydantic import BaseModel, Field


class DocRequest(BaseModel):
    template: str
    fields: dict[str, Any] = Field(default_factory=dict)
    format: str = "docx"
