# Omega · 辅导员数据智能体

面向高校辅导员的数据智能体平台：**跨系统取数 → 按口径出表 → 政策条文带来源作答 → 事务材料起稿**。
校园网内运行，可核对、带来源，全程只碰假数据。

> v1 阶段。考试月（12/7–1/15）每周投入 3–4h，只做 v1 必需功能。

---

## 三条命令启动（后端）

```bash
python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
curl http://127.0.0.1:8000/health
```

## 电脑端（5173）

```bash
cd front
npm install
copy .env.example .env        # VITE_API_BASE=http://127.0.0.1:8000；VITE_AI_BASE=http://127.0.0.1:8011
npm run dev                   # → http://127.0.0.1:5173
```

## 手机端（PWA）

```bash
cd mobile
python -m http.server 8080
# 手机打开 http://<电脑IP>:8080 → 右上角「接口设置」填 http://<电脑IP>:8000
```

## AI 服务（8011，**尚未合入 main**，在 `feat/liyuda-w4`）

```bash
pip install -r ai/requirements.txt
python -m ai.ingest            # 切块入库（已有 chunks 可跳过）
uvicorn ai.server:app --port 8011
```

## 契约 Mock（不想起后端时）

```bash
python tools/contract_stub/stub.py --port 8010    # 5 个接口全可用
python tools/contract_stub/smoke.py               # 18 条冒烟断言
# 浏览器打开 http://127.0.0.1:8010/ 看自检面板
```

---

## 当前状态（2026-12-20）

- **main 已合入**：后端（`app/`）、电脑端（`front/`）、手机端（`mobile/`）、契约与测试（`docs/` `mock/` `tools/`）、两族假数据（`data/`）。
- **未合入**：AI 服务（`feat/liyuda-w4`）——按 `docs/decisions.md` D-02 保持独立服务（端口 8011）。
- **关注页 v1 用假数据**，不接后端（D-01）；`/focus` 接口排到 v1.5。
- 前端两个环境变量：`VITE_API_BASE`（8000，报表/材料）、`VITE_AI_BASE`（8011，问答）。
- 契约 **v1.2**；合并后首验 **25/26**，唯一未过项是 `/doc` 缺 `fields`（T7，待定）。

---

## 文档在哪

| 文件 | 内容 | 谁该看 |
|---|---|---|
| [`docs/接口契约.md`](docs/接口契约.md) | **v1.2**：5 个接口、错误码、口径定义、两个 base、TBD | 全员 |
| [`docs/decisions.md`](docs/decisions.md) | D-01 关注页用假数据；D-02 AI 独立服务（8011） | 全员 |
| [`docs/联调清单.md`](docs/联调清单.md) | 联调顺序（数据→AI→桌面→手机→部署）+ 9 条 30 秒冒烟测试 | 全员 |
| [`docs/v1测试问题.md`](docs/v1测试问题.md) | 20 条 v1 用例（报表 10 + 问答 10） | 执行人 |
| [`docs/v1测试问题.xlsx`](docs/v1测试问题.xlsx) | 上表的可填写版（下拉选结论、自动汇总） | 执行人 |
| [`docs/验收记录-W4.md`](docs/验收记录-W4.md) | W4 验了什么、没验什么、为什么 | 全员 + 老师 |
| [`docs/验收记录-W5.md`](docs/验收记录-W5.md) | 合并后 main 首验：25/26，`/doc` 一项待定 | 全员 + 老师 |
| [`docs/周报-W4.md`](docs/周报-W4.md) | W4 周报 | 全员 |
| [`mock/`](mock/README.md) | 5 个接口的静态样例 JSON | 叶、苗 |
| [`tools/contract_stub/`](tools/contract_stub/README.md) | 零依赖 Mock 服务 + 冒烟测试 | 叶、苗、董 |

---

## 五类分工

| 轨道 | 负责人 | 范围 |
|---|---|---|
| R1 电脑端前端 | 叶沁宇 | 报表 / 关注 / 材料 三页 |
| R2 手机端 | 苗正宇 | 响应式 Web + PWA，不做原生 |
| R3 后端 / 数据库 | 董适琦 | FastAPI、SQLite、`/stats` `/doc`、部署 |
| R4 AI | 李昱达 | RAG、`/kb/search` `/ask`、评测 |
| R5 对接 / 外勤 | 李相君 | 契约、测试、试点、汇报 |

规则：接口字段**不私改**，要改先改 `docs/接口契约.md` 并升版本；决策写进 `docs/decisions.md`。

---

## 数据红线（违反一次就停下复盘）

1. 开发、演示、截图**只用假数据**；真实名单不进微信/QQ/公网 AI。
2. 真实数据只在校园网授权环境处理；导出文件用完即删。
3. 日志不记录明文姓名、学号、手机号；截图必须打码。
4. 密钥、账号、服务器密码只放 `.env`，不进 Git。
5. 不把真实学生数据发给外部模型 API。
6. 拿不准的数据默认"不能用"，先问李昱达和指导教师。

---

## 节奏

周一 30min 站会 · 周三 60min 技术对齐（有卡点才开）· 周五 2h 联调 · 周日 21:00 周报 · 每月最后周五 30min Demo。
