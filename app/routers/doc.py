"""POST /doc 材料草稿 + GET /doc/download/{id} 下载。主责 R3.5。"""
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from ..audit import audit_logger
from ..auth import require
from ..errors import ApiError, request_id as request_id_of
from ..models import DocRequest
from ..services.docgen import build_draft, find_docx, save_docx

router = APIRouter(tags=["材料"])


@router.post("/doc")
def create_doc(payload: DocRequest, request: Request, _role: str = Depends(require("doc"))):
    started = time.perf_counter()
    rid = request_id_of(request)

    if not isinstance(payload.fields, dict):
        raise ApiError("VALIDATION_ERROR", "fields 必须是对象", detail={"field": "fields"})

    draft, warnings = build_draft(payload.template, payload.fields)
    file_obj = None
    if payload.format == "docx":
        file_obj = save_docx(payload.template, draft)
        file_obj.pop("_path", None)

    took = int((time.perf_counter() - started) * 1000)
    audit_logger.log(rid, "doc", payload.template, "ok", f"warnings={len(warnings)}")
    return {
        "draft": draft,
        "template": payload.template,
        "warnings": warnings,
        "file": file_obj,
        "took_ms": took,
        "request_id": rid,
    }


@router.get("/doc/download/{fid}")
def download_doc(fid: str):
    path = find_docx(fid)
    if not path:
        raise HTTPException(status_code=404, detail="NOT_FOUND")
    return FileResponse(path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        filename=path.name)
