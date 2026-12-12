# 工作断点记录

**记录时间：** 2026-12-13（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 31 已完成“结果分页、方向待办与关键词相关论文”，实现、Web 实操、完整验证、文档和提交均在本批完成。
- FastAPI 健康版本为 `batch-31`，前端包版本为 `0.31.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `7584`；5173 与 8043 未监听。
- 完整 pytest 为 575 passed；前端 64 passed；typecheck、build、compileall、diff check 通过。
- demo 任务 `7e5bfbd3d349438b81c8862eec300ccd` 验证六视图、待办刷新恢复与方向相关度排序。
- 真实三源任务 `014d80b4084f4ca5a45481c93adb029d`：`software testing`，2021–2026，每源 20 条；三源各成功 20 条，去重 48 篇。
- 真实页面论文默认 20/48，关键词 30/200，核心论文 6/48；方向 6 个、相关论文 30 条。

## 正式入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

最终入口：

- `http://127.0.0.1:8000`

脚本只复用 `service=wenmai-api`、`runtime` 属性存在且严格等于 `production`、`version=batch-31` 的后端。端口被其他服务占用时拒绝覆盖。

## Batch 31 关键契约

- 论文默认 20 条，支持加载更多 20 条和每页 20/50/100；关键词默认 30 条，引用边默认 12 条，核心论文默认 6 条。
- 所有受控列表显示“当前显示 X / 共 Y”，不得静默截断。
- 方向待办以 `jobId + directionId` 去重，保存方向 ID/标题/类型/关键词、代表论文、论文范围、加入时间和来源查询。
- 待办面板支持刷新恢复、移除、清空、打开原分析、跳转论文范围；桌面为右侧抽屉，390px 为底部面板。
- 方向相关度公式：`0.30 关键词重叠 + 0.15 题名/摘要命中 + 0.15 图邻接 + 0.15 引用支持 + 0.10 年份新近度 + 0.15 元数据完整度`。
- 每一篇方向范围论文显示 0–1 相对分数、匹配关键词和理由；分数不是概率。
- 相关度排序按规范 DOI/paper_id 去重，并进行稳定排序；无方向范围时排序选项禁用。
- 方向 scope 写入 `direction` URL 参数，刷新后从结果方向重建关键词和论文范围。
- 活动来源仍固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 只保留历史展示。

## 证据目录

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31-live\
```

主要文件：

- `batch31/batch31-single-port-report.json`：五档视口 × 六视图、待办刷新、相关度和分页入口；
- `batch31/1440x900-direction-todo.png`：桌面待办面板；
- `batch31/1440x900-direction-paper-scope.png`：方向相关度论文范围；
- `batch31/390x844-direction-todo.png`：移动端待办面板；
- `batch31-live/live-search-report.json`：真实三源状态、真实分页与方向检查；
- `batch31-live/software-testing-overview-1440x900.png`；
- `batch31-live/software-testing-directions-1440x900.png`；
- `batch31-live/software-testing-directions-390x844.png`。

## 测试命令

```powershell
cd code
python -m pytest
python -m compileall src web app.py

cd frontend
npm test
npm run typecheck
npm run build

cd ../..
git diff --check
```

当前结果：

```text
python -m pytest -> 575 passed, 1 warning
npm test -> 64 passed
typecheck / build / compileall / diff check -> exit 0
```

## 真实来源

| 来源 | 状态 | 抓取 |
|---|---|---:|
| Crossref | success | 20 |
| OpenAlex | success | 20 |
| arXiv | success | 20 |

60 条记录去重为 48 篇；真实引用图仅 5 个节点、3 条边，因此引用表 12 条以上的加载更多未由真实样本触发，但 18 条边组件夹具已覆盖。

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`，确认 Batch 31 提交和工作树。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`README.md`、`DESIGN.md` 和本断点。
3. 检查 5173/8000/8043，只保留 `batch-31/production` 的 8000 正式服务。
4. 重新运行完整 Python/前端验证。
5. 需要联网复验时设置 `NO_PROXY`，再运行 `npm run acceptance:batch31` 与 `npm run acceptance:live-search`。

## 审查入口

- 分页与计数：`frontend/src/lib/pagination.ts`、`hooks/useVisibleItems.ts`、`components/ui/PaginationFooter.tsx`；
- 论文页与相关度：`frontend/src/features/papers/PapersView.tsx`、`PaperListItem.tsx`、`lib/directionRelevance.ts`；
- 方向待办：`frontend/src/lib/directionTodos.ts`、`hooks/useDirectionTodos.ts`、`features/todos/DirectionTodoPanel.tsx`；
- 方向 scope 与 URL：`frontend/src/lib/directionScope.ts`、`lib/urlState.ts`、`features/results/ResultsWorkspace.tsx`；
- 方向 API 分析：`src/analysis/direction_recommendation.py`、`web/serializers.py`；
- 自动化：`frontend/tests/ui-contracts.test.mjs`、`tests/test_frontend_build.py`、`tests/test_start_scripts.py`；
- 浏览器：`frontend/scripts/batch26-single-port-acceptance.mjs`、`frontend/scripts/batch25-live-search.mjs`。
