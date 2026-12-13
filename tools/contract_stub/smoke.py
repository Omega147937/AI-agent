"""Omega v1 契约冒烟测试：18 条断言，10 秒跑完。

用法：
    python tools/contract_stub/stub.py &          # 先起 Mock（或真实后端）
    python tools/contract_stub/smoke.py
    python tools/contract_stub/smoke.py --base http://127.0.0.1:8000

退出码：0 = 全部通过，1 = 有失败。可以直接接进 CI 或周五联调窗口。
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid

TIMEOUT = 10
BOUNDARY = "----omegastub" + uuid.uuid4().hex[:8]


def _request(method: str, url: str, json_body=None, multipart=None):
    headers = {}
    data = None
    if json_body is not None:
        data = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif multipart is not None:
        chunks = []
        for k, v in multipart.items():
            chunks.append(f"--{BOUNDARY}\r\n".encode())
            if isinstance(v, tuple):  # (filename, bytes)
                name_bytes = v[1]
                chunks.append(
                    f'Content-Disposition: form-data; name="{k}"; filename="{v[0]}"\r\n'
                    f"Content-Type: application/octet-stream\r\n\r\n".encode()
                )
                chunks.append(name_bytes + b"\r\n")
            else:
                chunks.append(
                    f'Content-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                )
        chunks.append(f"--{BOUNDARY}--\r\n".encode())
        data = b"".join(chunks)
        headers["Content-Type"] = f"multipart/form-data; boundary={BOUNDARY}"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read().decode("utf-8")
            return r.status, json.loads(raw) if raw else {}, dict(r.headers)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw), dict(e.headers)
        except json.JSONDecodeError:
            return e.code, {"_raw": raw}, dict(e.headers)


class Fail(AssertionError):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def run(base: str):
    base = base.rstrip("/")
    results: list[tuple[str, bool, str]] = []

    def case(name, fn):
        try:
            detail = fn() or ""
            results.append((name, True, detail))
        except Fail as e:
            results.append((name, False, str(e)))
        except Exception as e:  # noqa: BLE001
            results.append((name, False, f"{type(e).__name__}: {e}"))

    # ---------------------------------------------------------------- health
    def c_health():
        st, b, h = _request("GET", f"{base}/health")
        need(st == 200, f"HTTP {st}，期望 200")
        need(b.get("status") == "ok", "status != ok")
        need(bool(b.get("request_id")), "缺 request_id")
        need(bool(b.get("time")) and b["time"][:2] == "20", "time 不像 ISO 时间")
        need(h.get("X-Request-Id") == b["request_id"], "响应头 X-Request-Id 与 body 不一致")
        return f"version={b.get('version')} kb.chunks={b.get('kb', {}).get('chunks')}"

    def c_cors():
        _, _, h = _request("GET", f"{base}/health")
        need("Access-Control-Allow-Origin" in h, "缺 CORS 头，浏览器会拦")
        return h.get("Access-Control-Allow-Origin")

    # ---------------------------------------------------------------- /stats
    def c_stats():
        # 不传 caliber —— 验证 v1.1 的默认口径
        st, b, _ = _request(
            "POST",
            f"{base}/stats",
            multipart={"file": ("students_fake.xlsx", b"PK\x03\x04fake")},
        )
        need(st == 200, f"HTTP {st}")
        need(isinstance(b.get("table"), list) and b["table"], "table 为空或不是数组")
        need(isinstance(b.get("columns"), list) and b["columns"], "columns 为空或不是数组")
        need(b.get("rows") == len(b["table"]), "rows 与 table 长度不一致")
        need(isinstance(b.get("warnings"), list), "warnings 必须是数组")
        need(isinstance((b.get("caliber") or {}).get("rules"), list), "caliber.rules 缺失")
        need(bool(b["caliber"].get("generated_at")), "caliber.generated_at 缺失")
        keys_cols = [c["key"] for c in b["columns"]]
        keys_row = list(b["table"][0].keys())
        need(set(keys_cols) == set(keys_row), f"columns 与 table 字段不匹配：{keys_cols} vs {keys_row}")
        need(keys_cols == keys_row, "columns 顺序与 table 字段顺序不一致")
        need(isinstance(b.get("caliber_text"), str) and b["caliber_text"], "缺 caliber_text（v1.1）")
        need(b["caliber"].get("id") == "attendance_week", f"默认口径应为 attendance_week，实际 {b['caliber'].get('id')}")
        need(all(any("\u4e00" <= ch <= "\u9fff" for ch in k) for k in keys_cols), f"列名应为中文：{keys_cols}")
        return f"rows={b['rows']} cols={len(keys_cols)} 口径={b['caliber']['id']}"

    def c_stats_roster():
        st, b, _ = _request(
            "POST",
            f"{base}/stats",
            multipart={"file": ("students_fake.xlsx", b"PK\x03\x04fake"), "caliber": "by_college_class"},
        )
        need(st == 200, f"HTTP {st}")
        need(b["caliber"]["id"] == "by_college_class", "指定口径未生效")
        need([c["key"] for c in b["columns"]] == ["学院", "班级", "人数", "平均分", "缺考"],
             f"名单族列不对：{[c['key'] for c in b['columns']]}")
        return "名单族口径列正确"

    def c_stats_missing():
        st, b, _ = _request("POST", f"{base}/stats?case=missing", multipart={"file": ("a.xlsx", b"x")})
        need(st == 400, f"HTTP {st}")
        need(b.get("code") == "MISSING_COLUMN", b.get("code"))
        need(b.get("detail", {}).get("missing"), "缺 detail.missing")
        return f"missing={b['detail']['missing']}"

    def c_stats_empty():
        st, b, _ = _request("POST", f"{base}/stats?case=empty", multipart={"file": ("a.xlsx", b"")})
        need(st == 400 and b.get("code") == "EMPTY_FILE", f"{st} {b.get('code')}")
        return "EOF 空文件被拦"

    def c_stats_type():
        st, b, _ = _request("POST", f"{base}/stats?case=type", multipart={"file": ("a.txt", b"x")})
        need(st == 400 and b.get("code") == "BAD_FILE_TYPE", f"{st} {b.get('code')}")
        need(b.get("detail", {}).get("allowed"), "缺 detail.allowed")
        return "扩展名白名单返回"

    def c_stats_large():
        st, b, _ = _request("POST", f"{base}/stats?case=large", multipart={"file": ("big.xlsx", b"x")})
        need(st == 413 and b.get("code") == "FILE_TOO_LARGE", f"{st} {b.get('code')}")
        return "10MB 上限"

    def c_stats_caliber():
        st, b, _ = _request("POST", f"{base}/stats", multipart={"file": ("a.xlsx", b"x"), "caliber": "by_banji"})
        need(st == 422 and b.get("code") == "UNKNOWN_CALIBER", f"{st} {b.get('code')}")
        return "未知口径 422"

    # ---------------------------------------------------------------- /doc
    def c_doc():
        st, b, _ = _request(
            "POST", f"{base}/doc",
            json_body={"template": "notice", "fields": {"title": "冒烟测试通知", "audience": "全体本科生"}},
        )
        need(st == 200, f"HTTP {st}")
        need(bool(b.get("draft")), "draft 为空")
        need(isinstance(b.get("warnings"), list), "warnings 必须是数组")
        need(b.get("warnings"), "缺 deadline 应产生 warning，但没有")
        need((b.get("file") or {}).get("name", "").endswith(".docx"), "file.name 不是 docx")
        return f"draft {len(b['draft'])} 字，warnings={len(b['warnings'])}"

    def c_doc_bad_template():
        st, b, _ = _request("POST", f"{base}/doc", json_body={"template": "ppt", "fields": {}})
        need(st == 422 and b.get("code") == "UNKNOWN_TEMPLATE", f"{st} {b.get('code')}")
        return "未知模板 422"

    # ---------------------------------------------------------------- /kb/search
    def c_kb():
        st, b, _ = _request("POST", f"{base}/kb/search", json_body={"query": "请假超过三天怎么批", "top_k": 5})
        need(st == 200, f"HTTP {st}")
        need(len(b.get("results") or []) >= 3, f"只召回 {len(b.get('results') or [])} 条，要求 ≥3")
        for r in b["results"]:
            for k in ("id", "content", "source", "date", "score"):
                need(r.get(k) not in (None, ""), f"结果缺字段 {k}")
            need(0 <= r["score"] <= 1, f"score 应在 0–1，实际 {r['score']}")
        return f"{len(b['results'])} 条，首条 {b['results'][0]['source'][:20]}…"

    def c_kb_empty_query():
        st, b, _ = _request("POST", f"{base}/kb/search", json_body={"query": "   "})
        need(st == 422 and b.get("code") == "VALIDATION_ERROR", f"{st} {b.get('code')}")
        return "空 query 422"

    def c_kb_no_hit():
        st, b, _ = _request("POST", f"{base}/kb/search?case=empty", json_body={"query": "空结果测试"})
        need(st == 200, f"无命中必须 200，实际 {st}")
        need(b.get("results") == [], "无命中应返回空数组")
        return "无命中 200 + []"

    # ---------------------------------------------------------------- /ask
    def c_ask():
        st, b, _ = _request("POST", f"{base}/ask", json_body={"question": "请假三天以上找谁批"})
        need(st == 200, f"HTTP {st}")
        need(b.get("refused") is False, "refused 应为布尔 false")
        need(bool(b.get("sources")), "sources 为空")
        need(b["sources"][0]["source"] in b["answer"], "answer 里没引用来源文件名")
        return f"{len(b['sources'])} 个来源，{b.get('took_ms')}ms"

    def c_ask_refused():
        st, b, _ = _request("POST", f"{base}/ask", json_body={"question": "今天武汉天气怎么样"})
        need(st == 200, f"拒答必须 200，实际 {st}")
        need(b.get("refused") is True, "refused 应为 true")
        need(b.get("sources") == [], "拒答时 sources 必须为空数组")
        need(bool(b.get("reason")), "拒答必须给 reason")
        return f"reason={b['reason']}"

    def c_ask_timeout():
        st, b, _ = _request("POST", f"{base}/ask?case=timeout", json_body={"question": "任意问题"})
        need(st == 504 and b.get("code") == "MODEL_TIMEOUT", f"{st} {b.get('code')}")
        need(b.get("detail", {}).get("retryable") is True, "超时事件应标 retryable")
        return "60s 超时语义"

    # ---------------------------------------------------------------- 404
    def c_404():
        st, b, _ = _request("GET", f"{base}/nope")
        need(st == 404 and b.get("code") == "NOT_FOUND", f"{st} {b.get('code')}")
        need(bool(b.get("request_id")), "错误响应也要带 request_id")
        return "未知路径 404"

    case("S0  /health 200 + status=ok + request_id", c_health)
    case("S0  CORS 头存在（浏览器不拦）", c_cors)
    case("S3a /stats 默认口径 attendance_week + caliber_text + 中文列名", c_stats)
    case("S3a /stats 指定 by_college_class 列名正确", c_stats_roster)
    case("S3a /stats 缺列 → 400 MISSING_COLUMN", c_stats_missing)
    case("S3a /stats 空文件 → 400 EMPTY_FILE", c_stats_empty)
    case("S3a /stats 坏扩展名 → 400 BAD_FILE_TYPE", c_stats_type)
    case("S3a /stats 超大 → 413 FILE_TOO_LARGE", c_stats_large)
    case("S3a /stats 未知口径 → 422 UNKNOWN_CALIBER", c_stats_caliber)
    case("S3a /doc 200 + draft + warnings", c_doc)
    case("S3a /doc 未知模板 → 422 UNKNOWN_TEMPLATE", c_doc_bad_template)
    case("S2a /kb/search ≥3 条且带 source/date/score", c_kb)
    case("S2a /kb/search 空 query → 422", c_kb_empty_query)
    case("S2a /kb/search 无命中 → 200 + []", c_kb_no_hit)
    case("S2b /ask 有依据 + answer 含来源", c_ask)
    case("S2c /ask 越界问题 → refused=true", c_ask_refused)
    case("S2b /ask 超时 → 504 MODEL_TIMEOUT", c_ask_timeout)
    case("S0  未知路径 → 404 NOT_FOUND + request_id", c_404)

    # ---------------------------------------------------------------- 输出
    width = max(len(n) for n, _, _ in results)
    print(f"\n目标：{base}\n" + "-" * (width + 42))
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
    print("-" * (width + 42))
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"结果：{passed}/{total} 通过" + ("  ✅ 契约与实现一致" if passed == total else "  ❌ 有不一致项"))
    return 0 if passed == total else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8010")
    a = ap.parse_args()
    try:
        sys.exit(run(a.base))
    except urllib.error.URLError as e:
        print(f"连不上 {a.base}：{e}\n先跑 python tools/contract_stub/stub.py")
        sys.exit(2)
