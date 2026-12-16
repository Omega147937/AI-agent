# 接口契约 v1（与后端共用，唯一契约）

> 前端按此契约用 mock 先行开发。联调按 数据 → 接口 → 页面 顺序排查。

## POST /stats

请求：`multipart/form-data`：`file`（Excel），`caliber`（`学院+班级` / `学院` / `班级`）

返回 200：
```json
{
  "table": [{ "学院": "文学院", "班级": "汉语言1班", "人数": 30, "平均分": 78.5, "缺考": 2, "请假": 3 }],
  "columns": ["学院", "班级", "人数", "平均分", "缺考", "请假"],
  "caliber": "学院+班级",
  "total": 200
}
```

错误：空文件 / 缺列 / 非 Excel → `400` + `{ "code": 400, "message": "..." }`

## GET /focus

返回 `{ "list": [{ "id", "姓名", "学号", "学院", "班级", "类型", "日期", "依据", "来源" }], "total" }`

## POST /ask

请求 `{ "question": string }`；返回 `{ "answer", "sources": string[], "hit": boolean }`。无命中须明确拒答，`sources` 为空。

## POST /doc

请求 `{ "type": "通知"|"纪要", "points": string }`；返回 `{ "draft": string, "warnings": string[] }`。缺关键信息只进 `warnings`，不自动补。

## 冒烟测试（每接口 30 秒）

1. `/stats`：上传示例 → 返回 table 且行数 > 0；空文件返回 400。
2. `/focus`：返回列表，逐条可展开依据。
3. `/ask`：命中返回来源；乱问返回拒答。
4. `/doc`：填要点返回草稿；缺“时间”返回 warning。
