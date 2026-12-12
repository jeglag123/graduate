# 工作断点记录

**记录时间：** 2026-12-13（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 30 已完成“最终审查遗留修复（三源版本）”，实现、Web 实操、验证和文档准备提交。
- FastAPI 健康版本为 `batch-30`，前端包版本为 `0.30.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `32732`；5173 与 8043 未监听。
- 完整 pytest 为 575 passed；前端 55 passed；typecheck、build、compileall、pyflakes、vulture、diff check 通过。
- 真实三源任务 `f89cef8ed525487aa792eca678d9353d`：`software testing`，2021-2026，每源 5 条；Crossref、OpenAlex、arXiv 各成功 5 条，任务 `completed`，14 篇去重论文。
- 真实页面生成 6 个方向，覆盖 `emerging`、`bridging`、`foundational`；1440×900 与 390×844 检查通过。
- 隔离重试任务完成 Crossref + OpenAlex 合并来源健康、本次重试范围和来源 CSV 验证；40 张截图断言通过。

## 正式入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

最终入口：

- `http://127.0.0.1:8000`

脚本只复用 `service=wenmai-api`、`runtime` 属性存在且严格等于 `production`、`version=batch-30` 的后端。端口被其他服务占用时拒绝覆盖。

## Batch 30 关键契约

- 重试结果态从 `result.sources` 显示合并来源，并注明“本次仅重试 X；其余来源沿用重试前结果”。
- 公开 500 篇窗口按当前 `paper_ids` 重算 venue 篇数和平均被引。
- 代表论文全部截断的方向卡片移除，方向计数和 readiness 重建。
- 方向引用边证据只统计代表论文之间的边。
- 来源级绝对 deadline 转成 `timed_out/deadline_exceeded`，可用成功来源生成 `partial` 结果。
- 缺失 `/assets/*` 返回 404；重试快照不保存完整 `raw`/`source_records`。
- 活动来源仍固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 只保留历史展示。

## 证据目录

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-live\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-retry\
```

主要文件：

- `batch30/batch30-single-port-report.json`：六档视口 × 六视图、三行来源健康、方向页和趋势 CSV；
- `batch30-live/live-search-report.json`：真实三源状态与方向检查；
- `batch30-live/software-testing-overview-1440x900.png`：三源来源健康；
- `batch30-live/software-testing-directions-1440x900.png`；
- `batch30-live/software-testing-directions-390x844.png`；
- `batch30-retry/acceptance-report.json`：失败重试、合并来源、scope 文案、来源 CSV 和 40 张截图断言；
- `batch30-retry/1440x900-retry-completed.png`。

## 测试命令

```powershell
cd code
python -m pytest
python -m compileall src web app.py
python -m pyflakes src web tests/test_batch30_contracts.py
python -m vulture src web app.py --min-confidence 80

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
npm test -> 55 passed
typecheck / build / compileall / pyflakes / vulture / diff check -> exit 0 或无 findings
```

## 真实来源

| 来源 | 状态 | 抓取 | 耗时 |
|---|---|---:|---:|
| Crossref | success | 5 | 1.746 ms |
| OpenAlex | success | 5 | 3.559 ms |
| arXiv | success | 5 | 1.364 ms |

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`，确认 Batch 30 提交和工作树。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`README.md`、`DESIGN.md` 和本断点。
3. 检查 5173/8000/8043，只保留 `batch-30/production` 的 8000 正式服务。
4. 重新运行完整 Python/前端验证。
5. 需要联网复验时设置 `NO_PROXY`，再运行 `npm run acceptance:live-search`。

## 审查入口

- 活动来源常量：`src/models/__init__.py`；
- 严格健康身份：`scripts/health.ps1`、`start.ps1`、`start-backend.ps1`；
- 重试合并展示：`frontend/src/lib/jobState.ts`、`frontend/src/features/search/SourceHealth.tsx`、`frontend/src/features/workspace/WorkspacePage.tsx`；
- 公开结果边界：`web/serializers.py`；
- 方向生成与引用边：`src/analysis/direction_recommendation.py`；
- 来源级绝对 deadline：`web/job_runner.py`、`web/job_models.py`、`web/jobs.py`；
- 自动化：`tests/test_batch30_contracts.py`、`tests/test_start_scripts.py`、`frontend/tests/ui-contracts.test.mjs`；
- 浏览器：`frontend/scripts/batch23-acceptance.mjs`、`frontend/scripts/batch26-single-port-acceptance.mjs`、`frontend/scripts/batch25-live-search.mjs`。
