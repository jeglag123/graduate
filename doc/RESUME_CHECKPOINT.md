# 工作断点记录

**记录时间：** 2026-12-13（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 32 已完成最终审查遗留修复与冗余审计；实现、Web 实操、完整验证、文档和本地提交均在本批完成。
- 基线为 `6a0dd8e`；FastAPI 健康版本为 `batch-32`，前端包版本为 `0.32.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `40916`；5173 与 8043 未监听。
- 完整 pytest 为 577 passed；前端 69 passed；typecheck、build、compileall、pyflakes、vulture、diff check 均通过。
- 构建后的 `code/web/static/dist/.gitkeep` 与 Git HEAD blob 一致，不产生额外跟踪改动。

## 正式入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

最终入口：

- `http://127.0.0.1:8000`

脚本只复用 `service=wenmai-api`、`runtime=production` 且 `version=batch-32` 的后端。5173 仅用于显式 `-Dev` 热更新；8043 仅用于隔离验收，不进入正式交付链路。

## Batch 32 关键契约

- 公开结果 `limits` 始终包含 papers、keywords、citations、authors、venues、keyword_graph_nodes、citation_graph_nodes、graph_edges。
- 旧/持久化结果恢复时，论文 ID 交集过滤后仍按作者 500、期刊 200、关键词 200、引用 1000、关键词图 200/1000、引用图 500/1000 截断。
- 来源健康和结果头部统一使用 `result.sources`；结果来源为空时回退 `job.sources`，历史 `semantic_scholar` 只读展示。
- `direction` 只对匹配 job 生效；新检索或无 job 时 job、view、direction 一起清理。
- 方向卡根节点 ID 由 `directionAnchorId()` 生成；hash/hashchange 命中时自动展开证据 details。
- 待办导航链接先关闭抽屉，避免 `#root` 保持 inert；随后 hash 导航触发卡片展开。
- 引用表“另有候选边”使用结果引用图 `edges.length`，不是选中节点子集的表边数。
- 活动来源仍固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 不恢复。

## 证据目录

```text
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32\
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32-live\
```

主要文件：

- `batch32/batch32-single-port-report.json`：demo、36 项视口检查、hash 自动展开、direction 清理、控制台错误；
- `batch32/1440x900-direction-todo.png`；
- `batch32/1440x900-direction-paper-scope.png`；
- `batch32/390x844-direction-todo.png`；
- `batch32-live/live-search-report.json`：真实三源状态、分页、方向和移动端；
- `batch32-live/software-testing-overview-1440x900.png`；
- `batch32-live/software-testing-directions-1440x900.png`；
- `batch32-live/software-testing-directions-390x844.png`。

## 验收结果

- demo 任务：`e4e73579821b4d9bbc723fe98ca1446f`。
- 真实三源任务：`31d22e832be6446b850123879f72b7fe`，任务 `completed`。
- 查询：`software testing`，2021–2026，每源 20 条。
- Crossref / OpenAlex / arXiv 各成功 20 条；60 条记录去重为 48 篇。
- 论文首屏 20/48，页大小 50 可切换；关键词 30/200；核心论文 6/48。
- 方向 6 个，相关论文 30 条；方向加入待办、论文范围、相关度排序通过。
- 五档要求视口 `1440×900`、`1160×800`、`1024×768`、`768×1024`、`390×844` 均通过，额外覆盖 `1280×800`。
- 390px `scrollWidth=390`；浏览器控制台错误为 0。

## 测试命令

```powershell
cd code
python -m pytest
python -m compileall src web app.py
python -m pyflakes src web app.py tests/test_batch32_contracts.py
python -m vulture src web app.py --min-confidence 80

cd frontend
npm test
npm run typecheck
npm run build

cd ../..
git diff --check
git status --short --branch
```

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`，确认 Batch 32 提交和工作树。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`doc/CODE_AUDIT.md` 和本断点。
3. 检查 5173/8000/8043，只保留 `batch-32/production` 的 8000 正式服务。
4. 重新运行完整 Python/前端验证。
5. 联网复验时设置 `NO_PROXY`，再运行 `npm run acceptance:batch32` 与 `npm run acceptance:live-search`。

## 审查入口

- 公开结果窗口：`web/serializers.py`、`tests/test_batch32_contracts.py`；
- 来源合并与历史兼容：`frontend/src/lib/jobState.ts`；
- direction/job URL：`frontend/src/lib/urlState.ts`、`features/results/ResultsWorkspace.tsx`；
- 方向锚点与待办导航：`features/topics/DirectionCard.tsx`、`features/todos/DirectionTodoPanel.tsx`；
- 引用候选边：`features/citations/CitationsView.tsx`、`CitationTable.tsx`；
- 构建占位：`frontend/scripts/ensure-dist-gitkeep.mjs`；
- 浏览器：`frontend/scripts/batch26-single-port-acceptance.mjs`、`batch25-live-search.mjs`。
