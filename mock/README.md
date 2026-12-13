# mock/ — 5 个接口的样例响应

用途：前端（叶沁宇、苗正宇）在**后端一行代码都没有的时候**就能开工。

两个用法，任选：

1. **静态**：直接读这里的 `.json` 文件当假数据，页面用 `<script>` / `import` 加载。
2. **动态（推荐）**：跑 `python tools/contract_stub/stub.py`，得到 `http://127.0.0.1:8010` 的真 HTTP 服务，5 个接口都能 POST/GET，带 CORS，前端不用改一行代码就能切换后端。

| 文件 | 对应接口 |
|---|---|
| `health.json` | `GET /health` |
| `stats.json` | `POST /stats`（默认口径 `attendance_week`） |
| `doc.json` | `POST /doc` |
| `kb_search.json` | `POST /kb/search` |
| `ask.json` | `POST /ask`（有依据） |
| `ask_refused.json` | `POST /ask`（拒答，测前端 `refused` 分支） |
| `error_missing_column.json` | 错误体样例（`/stats` 缺列） |

⚠️ 这些是**契约样例**，不是团队实现。字段改了先改 `docs/接口契约.md`，再改这里。
⚠️ 所有内容均为**假数据**，不含任何真实姓名、学号、成绩（数据红线 D1.2）。
