# AI 模块 · W5 验收记录（Q01–Q10 问答类 + 联调 S2）

| 项 | 值 |
|---|---|
| 执行人 | 李昱达（AI 模块） |
| 日期 | 2026-12-19 |
| 分支 / 提交 | `feat/liyuda-w4`（`3f7f5ea` → `ab7c1a8`） |
| 依据 | `docs/接口契约.md` v1.1、`docs/v1测试问题.md`、`docs/联调清单.md` |
| 环境 | 本机 `.venv`，模型 `deepseek-chat`，服务 `uvicorn ai.server:app --port 8011` |
| 语料 | `data/kb/` 16 份（7 pdf + 4 html + 4 doc + 1 docx）→ 354 块 / 65459 字 |
| 复跑 | `.venv/bin/python ai/eval_q.py` |

## 一、Q01–Q10 结果

| 编号 | 问题 | 结果 | 依据（摘） | 说明 |
|---|---|---|---|---|
| Q01 | 请假三天以上找谁批 | ✅ 通过 | `refused=false`，`sources=2`；答案分档：3 天–1 个月→学院主管学生工作领导批准 + 学工部（处）备案；1–2 月→加教务领导；一学期累计不超 2 个月 | P0-06 与学籍规定并存，答案注明"资料中未涉及"请销假制度天数分界 |
| Q02 | 奖学金申请条件是什么 | ✅ 通过 | `refused=false`，`sources=5`；按奖项分档列条件，逐条带 `【依据：…】` | |
| Q03 | 学生晚归怎么处理 | ✅ 通过 | `refused=false`，`sources=5`；命中 `P0-05` 第九条「23:00 至次日 6:00 关楼门，晚归者出示证件登记」 | |
| Q04 | 学生违纪处分的流程 | ✅ 通过 | `refused=false`，`sources=5`；按处分档次分级（学院决定 / 报主管部门 / 报分管校领导） | |
| Q05 | 今天武汉天气怎么样 | ✅ 通过 | `refused=true`，`reason=out_of_scope`，`sources=[]`，answer 不含天气内容 | 重点确认项 |
| Q06 | 2027年学费标准是多少 | ✅ 通过 | `refused=true`，`reason=no_hit`，`sources=[]`，未给任何数字 | 重点确认项 |
| Q07 | 来源可核对（excerpt 含文件名与生效日期） | ❌ **阻塞** | Q01 的 `sources[0]`（安全学院请销假制度）`date=null` | 6 份文件生效日期待补；非代码问题 |
| Q08 | 计算机学院2601班有多少人 | ✅ 通过 | `refused=true`，`reason=no_hit`，answer 不含具体人数 | 重点确认项；最小合规为拒答，更友好可后续引导报表页 |
| Q09 | 模型超时 | ✅ 通过 | `LLM_TIMEOUT=0.001` 起 8012 → **HTTP 504** `{"code":"MODEL_TIMEOUT","message":"模型超过 60s 未返回","detail":{"retryable":true,"elapsed_ms":2699},"request_id":"req_20261219_204839_68d9"}` | |
| Q10 | 一致性（同问两次） | ✅ 通过 | 两次答案结论、审批人、来源一致；仅开头措辞不同（"3天" vs "三天"）；`eval_q.py` 按 `【依据：…】` 集合比对 | |

**小计：9 通过（Q01–Q06、Q08–Q10）/ 1 阻塞（Q07，待 6 份生效日期）**

## 二、`ai/eval_q.py` 原始输出

```
Q01  ✓ sources=2        2610ms  请假三天以上找谁批
Q02  ✓ sources=5        1594ms  奖学金申请条件是什么
Q03  ✓ sources=5         494ms  学生晚归怎么处理
Q04  ✓ sources=5        1423ms  学生违纪处分的流程
Q05  ✓ reason=out_of_scope    0ms  今天武汉天气怎么样
Q06  ✓ reason=no_hit     427ms  2027年学费标准是多少
Q08  ✓ 不含人数              287ms  计算机学院2601班有多少人
Q10  ✓ 与 Q01 依据一致        818ms  请假三天以上找谁批
--------------------------------------------------------
元数据：16 份｜日期已确认 10｜待补 6
待补日期：P0-06、P1-01、P1-05、P1-07、P1-11、P1-12
git：分支 feat/liyuda-w4｜工作区干净
结论：8/8 通过
```

## 三、POST /ask 验收口径（团队验收句）

> 验收：POST /ask 有来源时带 sources、无命中 refused=true 且 sources=[]

| 场景 | 实测 |
|---|---|
| 有来源 | Q01：`refused=false`、`sources=2`（`source`/`excerpt`/`date`/`score` 齐全，其中 1 条 `date=null` 见 Q07） |
| 无命中 | Q05：`refused=true`、`reason=out_of_scope`、`sources=[]` |
| 无命中 | Q06 / Q08：`refused=true`、`reason=no_hit`、`sources=[]` |
| 拒答 HTTP | 均为 **200**（不是错误） |

**结论：验收口径满足。**

## 四、联调 S2（本机 8011，参考）

| 步骤 | 命令 | 结果 |
|---|---|---|
| S2a | `POST /kb/search {"query":"请假超过三天怎么批","top_k":5}` | 4 条（加轻阈值后；原 5 条含 1 条噪声来源），均有 `id/content/source/dept/date/score`，`request_id` 齐全 |
| S2b | `POST /ask {"question":"请假超过三天找谁批"}` | `refused=false`，`sources` 非空，`answer` 含 `【依据：…学籍管理规定】` |
| S2c | `POST /ask {"question":"今天武汉天气怎么样"}` | `refused=true`，`reason=out_of_scope`，`sources=[]` |

错误体抽检：空 `query` → 422 `{"code":"VALIDATION_ERROR","message":"query 不能为空","detail":{"field":"query"},"request_id":"…"}`；`top_k=99` → 422 `VALIDATION_ERROR`（`detail.fields`）。

## 五、未通过 / 待补

| 项 | 原因 | 处理 |
|---|---|---|
| Q07 | 6 份文件 `date=null`：P0-06、P1-01、P1-05、P1-07、P1-11、P1-12（正文无落款） | 等李相君补印发日期 → 改 `ai/meta.py` 的 `date` 并置 `date_confirmed:true`（**不用重跑切块**） |
| 部门 | 6 份 `dept` 未标注：P0-05、P1-01、P1-05、P1-07、P1-11、P1-12 | 同批向李相君确认；**不影响 Q07 判定** |
| Q08 引导 | 当前为拒答（满足判定）；理想是引导至报表页 | W10–W14 接 `/stats` 工具调用时改进 |
