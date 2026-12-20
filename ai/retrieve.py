# -*- coding: utf-8 -*-
"""校情检索（R4.4 `/kb/search`）+ 供 `/ask` 复用的内部检索。

契约（docs/接口契约.md v1.1 §5）：
    请求 {query(1–200), top_k(1–20, 默认5), filters{dept, date_from, date_to}}
    响应 {results[{id, content, source, dept, date, score}], took_ms, request_id}
    要点：没结果返回 results: [] + 200；缺 source 的片段不返回；score 不做百分比换算。

两套分：BM25 原始分用于门控判断，接口对外给 0–1 的相似度（单调映射，见 to_score）。
来源信息不落在块里，由 ai/meta.py 实时补齐——改元数据无需重跑切块。
"""

import json
import time
from pathlib import Path

import jieba
from rank_bm25 import BM25Okapi

from ai.meta import get_meta

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_PATH = ROOT / "chunks.json"

TOP_K_DEFAULT = 5
TOP_K_MAX = 20
QUERY_MAX = 200
MIN_SCORE = 3.0        # BM25 原始分下限（低于视为不相关）
MIN_HIT_RATE = 0.5     # /ask 门控：问句实词在候选块中的命中率下限
LIGHT_HIT_RATE = 0.34  # /kb/search 轻阈值：滤掉纯噪声来源，保留宽松召回
SMOOTH = 4.0           # BM25 原始分 → 0–1 相似度的平滑系数

STOP = set("的 了 是 和 与 或 在 有 要 会 怎么 什么 哪些 多少 如何 需要 可以 "
           "请问 我 你 吗 呢 办法 规定 条件 办理 手续 最新 关于".split())

_chunks = None
_bm25 = None


def _ensure_loaded():
    global _chunks, _bm25
    if _chunks is not None:
        return
    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(f"缺少 {CHUNKS_PATH.name}，先运行：python -m ai.ingest")
    _chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
    _bm25 = BM25Okapi([list(jieba.cut(c["text"])) for c in _chunks])


def chunk_count() -> int:
    _ensure_loaded()
    return len(_chunks)


def tokens(query: str):
    return [w for w in jieba.cut(query) if w.strip()]


def content_tokens(query: str):
    """去掉停用词与单字后的实词，用于命中率判断。"""
    return [w for w in tokens(query) if len(w) > 1 and w not in STOP]


def hit_rate(query: str, text: str) -> float:
    ws = content_tokens(query)
    if not ws:
        return 1.0
    return sum(1 for w in ws if w in text) / len(ws)


def to_score(raw: float) -> float:
    """BM25 原始分 → 0–1 单调相似度。只做展示用，门控一律用原始分。"""
    if raw <= 0:
        return 0.0
    return round(raw / (raw + SMOOTH), 4)


def _meta_payload(chunk: dict, raw: float) -> dict:
    m = get_meta(chunk["file"])
    return {
        "id": chunk["id"],
        "content": chunk["text"],
        "source": m["source"],
        "dept": m["dept"],
        "date": m["date"],
        "score": to_score(raw),
        # 以下为内部字段，接口层会剔除
        "_raw_score": raw,
        "_file": chunk["file"],
        "_page": chunk["page"],
        "_article": chunk.get("article"),
    }


def _pass_filter(meta: dict, filters: dict) -> bool:
    if not filters:
        return True
    if filters.get("dept") and meta["dept"] != filters["dept"]:
        return False
    date = meta.get("date")
    if filters.get("date_from"):
        if date is None or date < filters["date_from"]:
            return False
    if filters.get("date_to"):
        if date is None or date > filters["date_to"]:
            return False
    return True


def search_raw(query: str, top_k: int = TOP_K_DEFAULT, filters: dict | None = None,
               strict: bool = False):
    """内部检索：返回 (命中列表, 是否达到门控)。

    strict=False（`/kb/search` 用）：只按分数截断，不做实词命中率过滤。
        该接口是"给用户看依据"，宽松召回更合适；合格与否由调用方判断。
    strict=True（`/ask` 用）：叠加实词命中率过滤，用于决定是否拒答。
    """
    _ensure_loaded()
    q = (query or "").strip()
    if not q:
        return [], False

    scores = _bm25.get_scores(tokens(q))
    order = scores.argsort()[::-1]
    picked = []
    for i in order:
        if len(picked) >= max(top_k * 4, 20):     # 多取一些，过滤掉不相关的再截断
            break
        raw = float(scores[i])
        if raw < MIN_SCORE:
            break
        chunk = _chunks[i]
        payload = _meta_payload(chunk, raw)
        if not _pass_filter(payload, filters or {}):
            continue
        hr = hit_rate(q, chunk["text"])
        if hr < (MIN_HIT_RATE if strict else LIGHT_HIT_RATE):
            continue
        picked.append(payload)
        if len(picked) >= top_k:
            break
    passed = bool(picked)
    return picked, passed


def search(query: str, top_k: int = TOP_K_DEFAULT, filters: dict | None = None,
           strict: bool = False) -> dict:
    """对外检索：返回契约 §5 的响应体（不含 request_id，由接口层补）。"""
    t0 = time.perf_counter()
    top_k = max(1, min(int(top_k or TOP_K_DEFAULT), TOP_K_MAX))
    picked, _ = search_raw(query, top_k, filters, strict=strict)
    results = [{k: v for k, v in p.items() if not k.startswith("_")} for p in picked]
    return {"results": results, "took_ms": int((time.perf_counter() - t0) * 1000)}


if __name__ == "__main__":
    for q in ["请假三天以上找谁批", "学生晚归怎么处理", "今天武汉天气怎么样"]:
        r = search(q, 3)
        print(f"\n问：{q}（{r['took_ms']} ms，{len(r['results'])} 条）")
        for x in r["results"]:
            print(f"  {x['score']:.2f} {x['source'][:22]:24} {x['date']} | {x['content'][:38]}")
