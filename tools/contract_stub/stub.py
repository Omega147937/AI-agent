"""Omega v1 契约 Mock 服务（零依赖，只用标准库）。

用法：
    python tools/contract_stub/stub.py            # 监听 http://127.0.0.1:8010
    python tools/contract_stub/stub.py --port 8000

它实现 docs/接口契约.md v1.0 的 5 个接口，返回契约样例数据，
让前端（叶沁宇 R1.3 / 苗正宇 R2.3）在后端还没写之前就能开发。

刻意内置了几种"坏情况"，方便前端把五态（空/错/超时/禁用/加载）都做出来：
    POST /stats?case=empty         → 400 EMPTY_FILE
    POST /stats?case=missing       → 400 MISSING_COLUMN
    POST /stats?case=type          → 400 BAD_FILE_TYPE
    POST /stats?case=large         → 413 FILE_TOO_LARGE
    POST /kb/search  (query 含"空") → 200 results=[]
    POST /ask?case=timeout         → 504 MODEL_TIMEOUT（延迟 1s）
    POST /ask  (问天气/与本项目无关) → 200 refused=true
    GET  /不存在的路径              → 404 NOT_FOUND

⚠️ 这是 Mock，不是团队实现。它的存在只为了让"5 个接口都有 mock"这条验收项成立。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D  # noqa: E402

ALLOW_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8010",
    "null",
}

CALIBER_RE = re.compile(r'name="caliber"\r\n\r\n([A-Za-z_]+)')
TEMPLATE_RE = re.compile(r'"template"\s*:\s*"([^"]*)"')
QUESTION_RE = re.compile(r'"question"\s*:\s*"([^"]*)"')
QUERY_RE = re.compile(r'"query"\s*:\s*"([^"]*)"')

OUT_OF_SCOPE = ("天气", "股票", "python怎么写", "写代码", "翻译", "电影", "篮球")


class Handler(BaseHTTPRequestHandler):
    server_version = "OmegaContractStub/" + D.VERSION
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------ 基础
    def _cors(self) -> None:
        origin = self.headers.get("Origin", "")
        allow = origin if origin in ALLOW_ORIGINS else "http://127.0.0.1:5173"
        self.send_header("Access-Control-Allow-Origin", allow)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Request-Id")
        self.send_header("Access-Control-Expose-Headers", "X-Request-Id")
        self.send_header("Vary", "Origin")

    def _send(self, code: int, body: dict | str, ctype: str = "application/json; charset=utf-8") -> None:
        payload = body.encode("utf-8") if isinstance(body, str) else json.dumps(
            body, ensure_ascii=False, indent=2
        ).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        rid = body.get("request_id") if isinstance(body, dict) else None
        if rid:
            self.send_header("X-Request-Id", rid)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)

    def _body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def log_message(self, fmt: str, *args) -> None:  # 安静一点
        sys.stderr.write("  %s %s\n" % (self.command, self.path))

    # ------------------------------------------------------------ 路由
    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/":
            return self._send(200, PANEL, "text/html; charset=utf-8")
        if path == "/health":
            return self._send(200, D.health())
        return self._send(404, D.ERR_NOT_FOUND(path))

    def do_POST(self) -> None:  # noqa: N802
        parts = urlsplit(self.path)
        path, case = parts.path.rstrip("/"), (parse_qs(parts.query).get("case") or [""])[0]
        raw = self._body()

        if path == "/stats":
            return self._stats(case, raw)
        if path == "/doc":
            return self._doc(raw)
        if path == "/kb/search":
            return self._kb(raw, case)
        if path == "/ask":
            return self._ask(raw, case)
        return self._send(404, D.ERR_NOT_FOUND(path))

    # ------------------------------------------------------------ 各接口
    def _stats(self, case: str, raw: bytes) -> None:
        if case == "empty" or not raw:
            return self._send(400, D.ERR_EMPTY_FILE())
        if case == "missing":
            return self._send(400, D.ERR_MISSING_COLUMN(["学号", "成绩"]))
        if case == "type":
            return self._send(400, D.ERR_BAD_FILE_TYPE())
        if case == "large":
            return self._send(413, D.ERR_FILE_TOO_LARGE())

        m = CALIBER_RE.search(raw.decode("utf-8", "ignore"))
        caliber = m.group(1) if m else D.DEFAULT_CALIBER  # v1.1：不传 caliber 用默认口径
        if caliber not in D.CALIBERS:
            return self._send(422, D.ERR_UNKNOWN_CALIBER())
        return self._send(200, D.stats(caliber))

    def _doc(self, raw: bytes) -> None:
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return self._send(422, D.ERR_VALIDATION("cannot_parse", "请求体不是合法 JSON"))
        tpl = payload.get("template") or "notice"
        if tpl not in D.DOC_TEMPLATES:
            return self._send(422, D.ERR_UNKNOWN_TEMPLATE())
        if not isinstance(payload.get("fields", {}), dict):
            return self._send(422, D.ERR_VALIDATION("fields_not_object", "fields 必须是对象"))
        return self._send(200, D.doc(tpl, payload.get("fields")))

    def _kb(self, raw: bytes, case: str) -> None:
        m = QUERY_RE.search(raw.decode("utf-8", "ignore"))
        query = (m.group(1) if m else "").strip()
        if not query:
            return self._send(422, D.ERR_VALIDATION("empty_query", "query 不能为空"))
        if case == "empty" or "空" in query:
            body = D.kb_search(query, 5)
            body["results"] = []
            return self._send(200, body)
        return self._send(200, D.kb_search(query, 5))

    def _ask(self, raw: bytes, case: str) -> None:
        if case == "timeout":
            time.sleep(1.0)
            return self._send(504, D.ERR_MODEL_TIMEOUT())
        m = QUESTION_RE.search(raw.decode("utf-8", "ignore"))
        q = (m.group(1) if m else "").strip()
        if not q:
            return self._send(422, D.ERR_VALIDATION("empty_question", "question 不能为空"))
        if any(k in q for k in OUT_OF_SCOPE):
            return self._send(200, D.ask_refused("out_of_scope"))
        return self._send(200, D.ask(q))


PANEL = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Omega 契约 Mock 自检</title>
<style>
:root{--ok:#0f9d58;--bad:#d93025;--ink:#1a1c1f;--mut:#6b7280;--line:#e5e7eb}
*{box-sizing:border-box}
body{margin:0;font:15px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;color:var(--ink);background:#f7f8fa}
.wrap{max-width:980px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--mut);font-size:13px;margin-bottom:24px}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.row{display:flex;justify-content:space-between;align-items:center;gap:8px}
.method{font:12px/1 ui-monospace,Consolas,monospace;color:#fff;background:#374151;border-radius:4px;padding:4px 6px}
.path{font:13px/1.4 ui-monospace,Consolas,monospace}
.badge{font-size:12px;padding:2px 8px;border-radius:999px;background:#eef1f4;color:var(--mut)}
.badge.ok{background:#e6f4ea;color:var(--ok)}
.badge.bad{background:#fce8e6;color:var(--bad)}
pre{margin:10px 0 0;background:#0f1115;color:#d7dae0;border-radius:8px;padding:10px;font-size:12px;
    overflow:auto;max-height:150px}
.bar{display:flex;gap:10px;align-items:center;margin:22px 0 18px;flex-wrap:wrap}
button{font:inherit;padding:8px 16px;border:1px solid var(--line);background:#fff;border-radius:8px;cursor:pointer}
button:hover{border-color:#c9ced6}
#sum{font-weight:600}
.note{margin-top:26px;font-size:13px;color:var(--mut);border-top:1px solid var(--line);padding-top:14px}
</style></head><body><div class="wrap">
<h1>Omega 契约 Mock · 自检面板</h1>
<div class="sub">docs/接口契约.md v1.0 · 5 个接口是否按契约返回</div>
<div class="bar"><button onclick="run()">重新自检</button><span id="sum" class="badge">未运行</span></div>
<div class="grid" id="grid"></div>
<div class="note">这是 Mock 服务，不是团队后端实现。前端请把 VITE_API_BASE 指向
<code>http://127.0.0.1:8010</code> 开发；后端就绪后改成 <code>http://127.0.0.1:8000</code>。</div>
</div>
<script>
const checks = [
  {m:"GET", p:"/health", body:null, want:200, name:"健康检查"},
  {m:"POST", p:"/stats", multipart:true, want:200, name:"统计出表"},
  {m:"POST", p:"/doc", body:{template:"notice", fields:{title:"测试通知", audience:"全体本科生"}}, want:200, name:"材料草稿"},
  {m:"POST", p:"/kb/search", body:{query:"请假超过三天怎么批", top_k:5}, want:200, name:"校情检索"},
  {m:"POST", p:"/ask", body:{question:"请假三天以上找谁批"}, want:200, name:"问答（有依据）"},
  {m:"POST", p:"/ask", body:{question:"今天武汉天气怎么样"}, want:200, name:"问答（应拒答）"},
];
const grid = document.getElementById("grid");
async function run(){
  const sum = document.getElementById("sum");
  sum.textContent = "运行中…"; sum.className = "badge";
  grid.innerHTML = ""; let pass = 0;
  for (const c of checks){
    let opts = {method:c.m, headers:{}};
    if (c.multipart){
      const fd = new FormData();
      fd.append("file", new Blob(["fake"]), "students_fake.xlsx");
      fd.append("caliber", "by_college_class");
      opts.body = fd;
    } else if (c.body){
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(c.body);
    }
    let status = "-", ok = false, text = "";
    try {
      const r = await fetch(c.p, opts);
      status = r.status;
      const j = await r.json();
      text = JSON.stringify(j, null, 2).slice(0, 900);
      ok = r.status === c.want
        && (c.name.includes("拒答") ? j.refused === true : true)
        && !!j.request_id;
    } catch(e){ text = String(e); }
    if (ok) pass++;
    grid.insertAdjacentHTML("beforeend", `<div class="card">
      <div class="row"><span><span class="method">${c.m}</span> <span class="path">${c.p}</span></span>
      <span class="badge ${ok?"ok":"bad"}">${ok?"PASS":"FAIL"} · ${status}</span></div>
      <div style="color:#6b7280;font-size:13px;margin-top:6px">${c.name}</div>
      <pre>${text.replace(/</g,"&lt;")}</pre></div>`);
  }
  sum.textContent = `${pass}/${checks.length} PASS`;
  sum.className = "badge " + (pass === checks.length ? "ok" : "bad");
}
run();
</script></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Omega v1 契约 Mock 服务")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8010)
    args = ap.parse_args()

    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"契约 Mock 已启动： http://{args.host}:{args.port}")
    print(f"自检面板：        http://{args.host}:{args.port}/")
    print("按 Ctrl+C 停止。")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
        srv.shutdown()


if __name__ == "__main__":
    main()
