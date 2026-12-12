# 工作断点记录

**记录时间：** 2026-12-13（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 29 已完成“移除 Semantic Scholar，保留三源运行”，实现准备提交。
- FastAPI 健康版本为 `batch-29`，前端包版本为 `0.29.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `20808`；5173 与 8043 未监听。
- 完整 pytest 为 563 passed；前端 54 passed；typecheck、build、compileall、diff check 均通过。
- 真实小样本任务 `9b8a7bdbf30e4cc097ac4f38029a93c7`：`software testing`，2021-2026，每源 5 条；Crossref、OpenAlex、arXiv 各成功 5 条，任务 `completed`，14 篇去重论文。
- Web 页面、任务 JSON 和能力接口均不再出现 Semantic Scholar 行或对应 429。
- 六档视口 × 六视图通过，来源健康固定三行；390px 页面无横向溢出。

## 正式入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

最终入口：

- `http://127.0.0.1:8000`

脚本只复用 `service=wenmai-api`、`runtime=production`、`version=batch-29` 的后端。端口被其他服务占用时拒绝覆盖。

## Batch 29 数据与接口

- 活动来源：`("crossref", "openalex", "arxiv")`；
- 已删除：`src/apis/semantic_scholar.py`、`tests/test_semantic_scholar.py`；
- `GET /api/capabilities`：只返回 `openalex_mailto_configured` 和 `sources`；
- 历史来源：`semantic_scholar` 通过 `retired=true` 保留旧结果展示；
- 历史失败来源不进入 `retry-failed`；
- 新搜索请求不接受 `semantic_scholar` 或旧 `semantic_scholar_api_key`；
- OpenAlex 稳定 User-Agent 和可选 `OPENALEX_MAILTO` 礼貌池保留。

## 真实证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26ae9-f2f0-72e2-bf51-0a60153b838b\batch29\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26ae9-f2f0-72e2-bf51-0a60153b838b\batch29-live\
```

主要文件：

- `batch29/batch29-single-port-report.json`：六档视口 × 六视图、三行来源健康和方向检查；
- `batch29/1440x900-direction-discovery.png`；
- `batch29/1440x900-direction-paper-scope.png`；
- `batch29/390x844-direction-discovery.png`；
- `batch29-live/live-search-report.json`：真实三源状态与方向检查；
- `batch29-live/software-testing-overview-1440x900.png`：三源来源健康；
- `batch29-live/software-testing-directions-1440x900.png`；
- `batch29-live/software-testing-directions-390x844.png`。

真实来源：

| 来源 | 状态 | 抓取 | 说明 |
|---|---|---:|---|
| Crossref | success | 5 | 约 1.72 ms |
| OpenAlex | success | 5 | 约 3.46 ms |
| arXiv | success | 5 | 约 1.86 ms |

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
python -m pytest -> 563 passed, 1 warning
npm test -> 54 passed
typecheck / build / compileall / diff check -> exit 0
```

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`，确认 Batch 29 提交和工作树。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`README.md`、`DESIGN.md` 和本断点。
3. 检查 8000/5173/8043，只保留 `batch-29/production` 的 8000 正式服务。
4. 重新运行完整 Python/前端验证。
5. 需要联网复验时设置 `NO_PROXY`，再运行 `npm run acceptance:live-search`。

## 审查入口

- 活动来源常量：`src/models/__init__.py`；
- 聚合器与执行器：`src/apis/aggregator.py`、`web/job_runner.py`；
- 请求与历史兼容：`web/schemas.py`、`web/serializers.py`、`web/jobs.py`；
- 前端来源注册：`frontend/src/lib/sources.ts`、`features/search/SourceSelector.tsx`；
- 历史展示与重试：`features/search/SourceHealth.tsx`、`lib/jobState.ts`；
- 自动化：`tests/test_batch29_contracts.py`、`frontend/tests/ui-contracts.test.mjs`；
- 浏览器：`frontend/scripts/batch26-single-port-acceptance.mjs`、`frontend/scripts/batch25-live-search.mjs`。
