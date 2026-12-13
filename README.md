# WUT 学生助手 · 桌面端（电脑端前端 · 叶沁宇 / R1）

考试月 v1 版本：**报表 / 关注 / 材料** 三页，上传 → 统计 → 下载主链路已跑通。后端未就绪时默认走本地 mock，接口字段按 `docs/api.md` 契约固定。

## 三条命令

```bash
npm install
npm run dev        # 本地开发，默认 http://127.0.0.1:5173
npm run build      # 产出 dist/
```

```bash
npm run preview    # 预览构建产物
```

## 三条任务路径

1. **报表**：下载示例数据 → 上传 → 选口径 → 生成统计 → 下载 Excel / CSV（`/report`）
2. **关注**：按类型筛选提示，点开看依据与来源（`/focus`）
3. **材料**：填要点生成通知/纪要初稿，缺信息只提示；下方校情问答带来源（`/material`）

## 接真实后端

设置环境变量 `VITE_API_BASE`，例如 `VITE_API_BASE=http://127.0.0.1:8000` 后重启 dev。未设置时全部走 `src/api/mock.js`（内置 200 行假数据）。接口契约见 `docs/api.md`，联调顺序：数据 → 接口 → 页面。

## 结构

```
src/
  router/          三条路由
  mock/            假数据（虚构，无真实姓名/学号）
  utils/stats.js   统计口径实现
  api/mock.js      mock 接口 + Excel 解析/下载
  components/      上传、来源卡、五态
  views/           报表 / 关注 / 材料
docs/
  frontend.md      页面结构图 / 路由表
  api.md           接口契约
```
