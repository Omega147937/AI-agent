"""POST /stats 统计出表 + GET /stats/calibers 口径清单。主责 R3.4。"""
from __future__ import annotations

import json
import time

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from ..audit import audit_logger
from ..auth import require
from ..errors import ApiError, request_id as request_id_of
from ..services.importer import CALIBERS, DEFAULT_CALIBER, stats_from_bytes

router = APIRouter(tags=["统计"])


@router.get("/stats/calibers")
def list_calibers():
    return {
        "default": DEFAULT_CALIBER,
        "calibers": [
            {"id": k, "name": v["name"], "description": v["description"]}
            for k, v in CALIBERS.items()
        ],
    }


@router.post("/stats")
async def stats(
    request: Request,
    file: UploadFile = File(...),
    caliber: str | None = Form(default=None),
    sheet: str | None = Form(default=None),
    mapping: str | None = Form(default=None),
    _role: str = Depends(require("stats")),
):
    started = time.perf_counter()
    rid = request_id_of(request)
    data = await file.read()

    parsed_mapping = None
    if mapping:
        try:
            parsed_mapping = json.loads(mapping)
        except json.JSONDecodeError as exc:
            raise ApiError("VALIDATION_ERROR", "mapping 不是合法 JSON", detail={"reason": str(exc)}) from exc

    try:
        result = stats_from_bytes(
            data, file.filename or "", caliber or DEFAULT_CALIBER,
            sheet or "", parsed_mapping,
        )
    except ApiError as exc:
        audit_logger.log(rid, "stats", file.filename or "", "error", exc.code, exc.http)
        raise

    result["took_ms"] = int((time.perf_counter() - started) * 1000)
    result["request_id"] = rid
    audit_logger.log(rid, "stats", file.filename or "", "ok",
                     f"caliber={result['caliber']['id']}, rows={result['rows']}")
    return result
