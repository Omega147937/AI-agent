"""OMEGA 后端入口：FastAPI + 中间件 + CORS + 统一异常 + /health。

契约唯一来源：docs/接口契约.md v1.1。字段名/错误码/口径以它为准，不在代码里另立标准。
"""
from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .audit import audit_logger
from .config import settings
from .db import init_db
from .errors import ApiError, request_id as request_id_of
from .routers import doc, stats

TZ8 = timezone(timedelta(hours=8))


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)

# CORS（契约 §1.5）：三个前端源 + 暴露 X-Request-Id
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-Id"],
)


@app.middleware("http")
async def tracelog(request: Request, call_next):
    rid = request.headers.get("X-Request-Id") or f"req_{datetime.now(TZ8):%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:4]}"
    request.state.request_id = rid
    started = time.perf_counter()
    response = await call_next(request)
    took = (time.perf_counter() - started) * 1000
    response.headers["X-Request-Id"] = rid
    audit_logger.log(rid, request.method, request.url.path,
                     "ok" if response.status_code < 400 else "error",
                     f"{took:.0f}ms", response.status_code)
    return response


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    return exc.to_response(request)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return ApiError("VALIDATION_ERROR", detail={"errors": exc.errors()[:5]}).to_response(request)


@app.exception_handler(Exception)
async def internal_handler(request: Request, exc: Exception):
    return ApiError("INTERNAL_ERROR", detail={"reason": str(exc)[:200]}).to_response(request)


app.include_router(stats.router)
app.include_router(doc.router)


@app.get("/health")
def health(request: Request):
    rid = request_id_of(request)
    # kb 状态从 data/chunks.jsonl 读行数（AI 轨产出），没有就 ready=false，不返回 5xx
    from .config import ROOT
    chunks = 0
    kb_path = ROOT / "data" / "chunks.jsonl"
    if kb_path.exists():
        with kb_path.open(encoding="utf-8") as f:
            chunks = sum(1 for _ in f)
    return {
        "status": "ok",
        "version": settings.version,
        "time": datetime.now(TZ8).isoformat(timespec="seconds"),
        "kb": {"ready": chunks > 0, "chunks": chunks},
        "model": settings.model,
        "request_id": rid,
    }
