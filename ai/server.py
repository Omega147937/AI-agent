# -*- coding: utf-8 -*-
"""AI 模块 HTTP 接口（R4.4 /kb/search、R4.5 /ask）。

只导出 `router`，由董适琦在 app/main.py 里一行 include_router 挂上：
    from ai.server import router as ai_router
    app.include_router(ai_router)
本地单跑（不依赖 app/）：
    uvicorn ai.server:app --port 8001 --reload

契约 v1.1 要点：
    - 请求/响应 snake_case；数组不用 null；所有响应带 request_id
    - 拒答也是 200；/kb/search 空结果是 results: []，不是 404
    - 错误体 {code, message, detail, request_id}
    - 模型超时 → 504 MODEL_TIMEOUT + detail.retryable=true
"""

import random
import time
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field

from ai import answer as qa
from ai import retrieve

CST = timezone(timedelta(hours=8))

router = APIRouter(tags=["ai"])


def new_request_id() -> str:
    now = datetime.now(CST)
    return f"req_{now:%Y%m%d_%H%M%S}_{random.randint(0x1000, 0xffff):04x}"


def err(status: int, code: str, message: str, detail=None, request_id: str | None = None):
    return JSONResponse(
        status_code=status,
        content={"code": code, "message": message, "detail": detail or {},
                 "request_id": request_id or new_request_id()},
    )


class Filters(BaseModel):
    dept: str | None = None
    date_from: str | None = None
    date_to: str | None = None


class SearchReq(BaseModel):
    query: str = Field(..., max_length=200)
    top_k: int = Field(5, ge=1, le=20)
    filters: Filters | None = None


class AskReq(BaseModel):
    question: str = Field(..., max_length=500)
    top_k: int = Field(5, ge=1, le=20)
    filters: Filters | None = None


def _rid(request: Request) -> str:
    """同一请求的 request_id 唯一来源：中间件写入 request.state.rid（含客户端传入值）。"""
    rid = getattr(request.state, "rid", None)
    if not rid:
        rid = (request.headers.get("X-Request-Id") or "").strip() or new_request_id()
        request.state.rid = rid
    return rid


@router.get("/health")
def health(request: Request):
    """健康检查。KB 未就绪用 kb.ready=false 表达，不返 5xx（否则部署探活会误判）。"""
    rid = _rid(request)
    try:
        n = retrieve.chunk_count()
        ready = n > 0
    except Exception:
        n, ready = 0, False
    return {
        "status": "ok",
        "version": "0.1.1",
        "time": datetime.now(CST).isoformat(timespec="seconds"),
        "kb": {"ready": ready, "chunks": n},
        "model": qa.MODEL,
        "request_id": rid,
    }


@router.post("/kb/search")
def kb_search(req: SearchReq, request: Request):
    rid = _rid(request)
    if not req.query.strip():
        return err(422, "VALIDATION_ERROR", "query 不能为空", {"field": "query"}, rid)
    try:
        out = retrieve.search(req.query, req.top_k,
                              req.filters.model_dump() if req.filters else None)
    except FileNotFoundError:
        return err(503, "NO_KNOWLEDGE_BASE", "知识库未初始化，请先运行 python -m ai.ingest", {}, rid)
    out["request_id"] = rid
    return out


@router.post("/ask")
def ask(req: AskReq, request: Request):
    rid = _rid(request)
    if not req.question.strip():
        return err(422, "VALIDATION_ERROR", "question 不能为空", {"field": "question"}, rid)
    t0 = time.perf_counter()
    try:
        out = qa.answer(req.question, req.top_k,
                        req.filters.model_dump() if req.filters else None)
    except TimeoutError:
        return err(504, "MODEL_TIMEOUT", "模型超过 60s 未返回",
                   {"retryable": True, "elapsed_ms": int((time.perf_counter() - t0) * 1000)}, rid)
    except FileNotFoundError:
        return err(503, "NO_KNOWLEDGE_BASE", "知识库未初始化，请先运行 python -m ai.ingest", {}, rid)
    except Exception as e:
        return err(502, "MODEL_ERROR", f"模型调用异常：{type(e).__name__}", {"retryable": True}, rid)
    out["request_id"] = rid
    return out


app = FastAPI(title="Omega AI 模块（李昱达 R4.4/R4.5）", version="0.1.1")
app.include_router(router)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """契约 §1.3：客户端可选带 X-Request-Id；不带则服务端生成。响应头与 body 同一 id。"""
    rid = (request.headers.get("X-Request-Id") or "").strip() or new_request_id()
    request.state.rid = rid
    response = await call_next(request)
    response.headers["X-Request-Id"] = rid
    return response


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """把 FastAPI 默认的 {"detail":[...]} 换成契约统一错误体。"""
    fields = [{"loc": ".".join(str(x) for x in e.get("loc", [])),
               "msg": e.get("msg", "")} for e in exc.errors()]
    return err(422, "VALIDATION_ERROR", "入参不合法", {"fields": fields}, _rid(request))

