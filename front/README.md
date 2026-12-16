# WUT 学生助手 · 桌面端前端（叶沁宇 / R1）

> 本文件位于仓库 **`front/` 目录**，对应 `front` 分支。
> **不要**把它放到仓库根目录，也不要在合并时覆盖 main 分支根目录的 `README.md`（苗的 `mobile/README.md` 同理）。

考试月 v1 版本：**报表 / 关注 / 材料** 三页，上传 → 统计 → 下载主链路已跑通。后端未就绪时默认走本地 mock，接口字段按 `docs/api.md` 契约固定。

## 三条命令

在 `front/` 目录下执行（不是在仓库根目录）：

```bash
cd front
npm install
npm run dev        # 本地开发，默认 http://127.0.0.1:5173
npm run build      # 产出 front/dist/
npm run preview    # 预览构建产物
```

> ⚠️ `index.html` 第 10 行引用 `/src/main.js`。**必须把整个 `src/` 目录一起提交**，否则 dev server 会 404 白屏。本目录已包含完整的 `src/`（11 个文件，含 3 个 `.vue` 页面）。

## 三条任务路径

1. **报表**：下载示例数据 → 上传 → 选口径 → 生成统计 → 下载 Excel / CSV（`/report`）
2. **关注**：按类型筛选提示，点开看依据与来源（`/focus`）
3. **材料**：填要点生成通知/纪要初稿，缺信息只提示；下方校情问答带来源（`/material`）

## 目录结构（与仓库实际路径一致）

```
front/
  index.html              入口，引用 /src/main.js
  package.json
  vite.config.js
  src/
    main.js               应用入口
    App.vue               侧栏 + 顶栏 + 路由出口 + 角色权限
    router/index.js       三条路由（报表/关注/材料）
    views/                ReportView.vue / FocusView.vue / MaterialView.vue
    components/           SourceCard.vue / StateBlock.vue（五态）
    api/mock.js           mock 接口 + Excel 解析/下载
    mock/fakeData.js      200 行假数据 + 关注/问答数据
    utils/stats.js        统计口径实现
    styles.css
  docs/
    frontend.md           页面结构图 / 路由表
    api.md                接口契约 v1 + 冒烟测试
    周报-W4.md            W4 周报
  scripts/stats.py        A3.1 pandas 统计脚本
  A5.1-exercise.html      A5.1 练习（见下方说明）
```

## 关于 A5.1 练习文件

`A5.1-exercise.html` 是 **A5.1「HTML/CSS/JavaScript」的练习题**（两栏布局 + `fetch('/health')`），**不是报表页**，不能作为"报表跑通"的证据。

报表页的证据是：
- 代码：`src/views/ReportView.vue`
- 运行截图：按"下载示例数据 → 上传 → 生成 → 下载"走一遍后截图，放 `docs/`（尚未补，见周报卡点）

## 接真实后端

设置环境变量 `VITE_API_BASE`，例如 `VITE_API_BASE=http://127.0.0.1:8000` 后重启 dev。未设置时全部走 `src/api/mock.js`（内置 200 行假数据）。接口契约见 `docs/api.md`，联调顺序：数据 → 接口 → 页面。
