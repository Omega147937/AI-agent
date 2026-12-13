# 契约 Mock 服务（零依赖）

后端一行代码都没有的时候，让前端先开工。

```bash
python tools/contract_stub/stub.py            # → http://127.0.0.1:8010
python tools/contract_stub/smoke.py           # 17 条冒烟断言
```

浏览器打开 `http://127.0.0.1:8010/` 是自检面板，6 个请求全部 PASS 才算契约自洽。

## 文件

| 文件 | 作用 |
|---|---|
| `data.py` | 唯一的规范数据源（全部假数据）；错误体构造器 |
| `stub.py` | stdlib `http.server` 实现的 5 接口 + CORS + 自检面板 |
| `smoke.py` | 17 条断言，退出码 0/1，可直接接进 CI |
| `gen_mock.py` | 把 `data.py` 导出成 `mock/*.json`（前端静态引用用） |

## 前端怎么接

```bash
# .env.development
VITE_API_BASE=http://127.0.0.1:8010
```

后端就绪后只改这一行成 `http://127.0.0.1:8000`，前端代码不用动。

## 内置的"坏情况"（用来做五态）

| 请求 | 返回 |
|---|---|
| `POST /stats?case=empty` | 400 `EMPTY_FILE` |
| `POST /stats?case=missing` | 400 `MISSING_COLUMN`（`detail.missing`） |
| `POST /stats?case=type` | 400 `BAD_FILE_TYPE` |
| `POST /stats?case=large` | 413 `FILE_TOO_LARGE` |
| `POST /kb/search`（query 含"空"） | 200 `results: []` |
| `POST /ask?case=timeout` | 504 `MODEL_TIMEOUT`（延迟 1s） |
| `POST /ask`（问天气/写代码等越界问题） | 200 `refused: true` |

## 边界（别误用）

- ❌ 这不是团队后端实现，不参与部署，不进生产。
- ❌ 不连数据库、不调模型，返回的是 `data.py` 里的固定假数据。
- ✅ 唯一目的：让"5 个接口都有 mock"这条验收项成立，让前端/联调不被后端阻塞。

改字段顺序：先改 `docs/接口契约.md` → 再改 `data.py` → 跑 `gen_mock.py` + `smoke.py`。
