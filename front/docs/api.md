# 接口契约 v1.1（前端消费说明）

> 权威文档在仓库根目录 `docs/接口契约.md`（v1.1 冻结，2026-12-13）。本文件只记前端消费要点。
> 决策背景见 `docs/契约v1.1-决议.md`。

## 基址（环境变量）

| 变量 | 用途 | 示例 |
|---|---|---|
| `VITE_API_BASE` | 后端（`/stats`、`/doc`、`/stats/calibers`） | `http://127.0.0.1:8000` |
| `VITE_AI_BASE` | AI 独立服务（`/ask`、`/kb/search`），**不在后端 8000 上** | `http://127.0.0.1:8002` |

未配置对应变量时走本地 mock，页面始终可跑。

## 4 条铁律（评审 12/16 + 契约 v1.1）

1. **口径传 id，不传中文标签**：`by_college_class` / `by_class` / `by_college` / `attendance_week` / `attendance_by_class`。
2. **下拉选项从 `GET /stats/calibers` 获取**（接口不可用回退本地常量，不白屏）。
3. **结果区显示 `caliber_text`**（字符串），不显示 `result.caliber`（对象会变成 `[object Object]`）；`caliber` 对象保留给机器核对。
4. **`columns` 是 `[{key,title,type}]`**：按 `columns[].key` 取值、用 `title` 作表头；`key` 是中文列名（如 `学院`、`人数`），前端不写死列。

## POST /stats

入参 `multipart/form-data`：`file`（必填）、`caliber`（可选，id）、`sheet`、`mapping`。
返回：`table`、`columns[{key,title,type}]`、`caliber{id,name,description}`、`caliber_text`、`rows`、`warnings[{level,message}]`、`took_ms`、`request_id`。
错误按 `code` 分支：`EMPTY_FILE`/`BAD_FILE_TYPE`/`FILE_TOO_LARGE`/`MISSING_COLUMN`/`UNKNOWN_CALIBER`/`VALIDATION_ERROR`。

## POST /doc

入参 `{ template: "notice"|"minutes", fields: {...}, format?: "docx"|"text" }`——**fields 必填且必须包一层**，不能平铺。
返回：`draft`、`template`、`warnings[{field,level,message}]`（取 `message`）、`file|null`、`request_id`。
缺关键信息不报错、不自动编，进 `warnings`。

## POST /ask（AI 独立服务）

入参 `{ question, top_k?, filters? }`。返回 `answer`、`sources[{id,source,excerpt,date,score}]`、`refused`、`reason`。
无依据必须拒答（`refused:true`，`sources:[]`）。**地址由 `VITE_AI_BASE` 指定，不就是后端 `/api`**。

## GET /focus（关注页，待定）

契约 v1.1 暂无关注接口。当前走本地 mock；W6 与李相君确认是否补接口后再接真实。

## 冒烟测试（30 秒/接口）

1. `/stats`：上传示例 → 中文表头 + 中文口径；空文件返回 `EMPTY_FILE`。
2. `/doc`：填 fields → 草稿；清空 deadline → warnings 里出现 `message`。
3. `/ask`：命中返回来源；乱问返回 `refused:true`。
4. `/stats/calibers`：返回 5 个口径 id。
