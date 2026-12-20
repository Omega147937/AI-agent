# ai/ · Omega AI 模块（R4.2–R4.5）

校情问答：**语料切块 → 检索 → 带引用作答 / 拒答**。主责：李昱达。

## 依赖与启动

```bash
cd ~/Desktop/AI-agent
python3 -m venv .venv                       # 若尚无 .venv
.venv/bin/pip install -r ai/requirements.txt

# 1) 环境变量：仓库根目录 .env（不进 git）
#    LLM_API_KEY=sk-xxx
#    LLM_BASE_URL=https://api.deepseek.com/v1
#    LLM_MODEL=deepseek-chat
#    LLM_TIMEOUT=60

# 2) 切块（已有 chunks.json 可跳过；语料/切块逻辑变更后必须重跑）
.venv/bin/python -m ai.ingest

# 3) 启动服务
.venv/bin/uvicorn ai.server:app --port 8011 --reload
```

**端口约定**

| 场景 | 端口 | 说明 |
|---|---|---|
| 本模块独立调试 | **8011** | `uvicorn ai.server:app --port 8011` |
| 合入 `app/` 后 | **8000** | 由董适琦在 `app/main.py` 里 `include_router`，随主服务走 |

合入方式（董适琦侧一行）：

```python
from ai.server import router as ai_router
app.include_router(ai_router)
```

## 接口（契约 v1.1）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 返回 `kb.chunks`（当前 354）、`model` |
| POST | `/kb/search` | `{query, top_k, filters?}` → `{results[{id,content,source,dept,date,score}],took_ms,request_id}` |
| POST | `/ask` | `{question, top_k, filters?}` → `{answer,sources[...],refused,reason,took_ms,model,request_id}` |

拒答也是 200，`refused=true`、`sources=[]`，`reason ∈ no_hit | low_score | out_of_scope`。错误体 `{code,message,detail,request_id}`；超时 504 `MODEL_TIMEOUT`（`detail.retryable=true`）。

```bash
curl -s -X POST localhost:8011/kb/search -H "Content-Type: application/json" \
  -d '{"query":"请假超过三天怎么批","top_k":5}'

curl -s -X POST localhost:8011/ask -H "Content-Type: application/json" \
  -d '{"question":"请假超过三天找谁批"}'

curl -s -X POST localhost:8011/ask -H "Content-Type: application/json" \
  -d '{"question":"今天武汉天气怎么样"}'
```

## 自测

```bash
.venv/bin/python ai/eval_q.py     # Q01–Q10 代表用例；有失败退出码 1
```

## 文件

| 文件 | 职责 |
|---|---|
| `ingest.py` | `data/kb/` 下 pdf/docx/doc/html → 按「第X条」切块 → `chunks.json`（未登记 meta 不入库） |
| `meta.py` | 16 份文件的 `source/dept/date/level/audience`；`date=None` 表示原文无落款、待补 |
| `retrieve.py` | `/kb/search`：宽松召回 + `search_raw(strict=True)` 门控 |
| `answer.py` | `/ask`：prompt + 三因拒答 |
| `server.py` | FastAPI `router` + `app` |
| `eval_q.py` | Q01–Q10 自测 |

语料：`data/kb/` 16 份（7 pdf + 4 html + 4 doc + 1 docx）；`data/_excluded/` 为不入库的留档（研究生规定）。
