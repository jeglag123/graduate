# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 28 已完成“新兴方向、交叉方向与相关论文推荐”，基线 `9099b14`，当前实现准备提交。
- FastAPI 健康版本为 `batch-28`，前端包版本为 `0.28.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `37488`；5173 与 8043 均未监听。
- Python 完整测试 640 passed；前端 51 passed；typecheck、build、compileall、diff check 均通过。
- demo 已实测三类方向分组、证据展开、相关论文、DOI 和“筛选到论文”范围跳转。
- 真实小样本任务 `9f62272ba99a408897919f3e0429e014`：`software testing`，2021–2026，每源 5 条；Crossref/OpenAlex/arXiv 成功，S2 `rate_limited`；14 篇去重论文。
- 真实结果生成 6 个方向，覆盖 `emerging`、`bridging`、`foundational`；相关论文 25 条；桌面和 390px Web 检查通过。

## 正式入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:S2_API_KEY = "..." # 可选
$env:NO_PROXY = "api.openalex.org,api.crossref.org,api.semanticscholar.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

最终入口：

- `http://127.0.0.1:8000`

脚本只复用 `service=wenmai-api`、`runtime=production`、`version=batch-28` 的后端。端口被其他服务占用时拒绝覆盖。

## Batch 28 数据与接口

- `PipelineResult.direction_recommendations`：三类方向列表；
- `PipelineResult.direction_readiness_messages`：整体方向数据边界；
- 结果 JSON：`direction_recommendations`；
- 结果诊断：`diagnostics.direction_readiness_messages`；
- 前端类型：`DirectionRecommendation`、`DirectionKeywordEvidence`、`RelatedPaperRecommendation`；
- 方向到论文范围：`lib/directionScope.ts`。

方向字段只来自标准化 `Paper`、趋势、关键词图和引用图，不输出 `raw` API 数据、邮箱或 Key。相关论文已排除代表论文、重复 `paper_id` 和重复 DOI。

## 真实证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28-live\
```

主要文件：

- `batch28-single-port-report.json`：六档视口 × 六视图、方向展开和论文范围检查；
- `1440x900-direction-discovery.png`：桌面方向发现与证据展开；
- `1440x900-direction-paper-scope.png`：方向范围跳转；
- `390x844-direction-discovery.png`：移动方向发现；
- `batch28-live/live-search-report.json`：真实四源状态与方向检查；
- `batch28-live/software-testing-directions-1440x900.png`；
- `batch28-live/software-testing-directions-390x844.png`。

真实来源：

| 来源 | 状态 | 抓取 | 说明 |
|---|---|---:|---|
| Crossref | success | 5 | 约 1.28 ms |
| OpenAlex | success | 5 | 约 2,748 ms |
| Semantic Scholar | failed | 0 | `rate_limited`，可重试 |
| arXiv | success | 5 | 约 1.04 ms |

当前环境 `OPENALEX_MAILTO` 与 `S2_API_KEY` 均未配置；没有把 S2 429 伪报为成功。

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
python -m pytest -> 640 passed, 1 warning
npm test -> 51 passed
typecheck / build / compileall / diff check -> exit 0
```

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`，确认 Batch 28 提交和工作树。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`README.md`、`DESIGN.md` 和本断点。
3. 检查 8000/5173/8043，只保留 batch-28 production 的 8000 正式服务。
4. 重新运行完整 Python/前端验证。
5. 需要联网复验时设置来源环境变量，再运行 `npm run acceptance:live-search`。

## 审查入口

- 后端算法：`src/analysis/direction_recommendation.py`；
- Pipeline 接线：`src/pipeline.py`；
- 结果契约：`web/serializers.py`、`web/schemas.py`；
- 前端方向页：`frontend/src/features/topics/`；
- 论文范围：`frontend/src/lib/directionScope.ts`、`frontend/src/features/papers/PapersView.tsx`；
- 自动化：`tests/test_batch28_recommendations.py`、`frontend/tests/ui-contracts.test.mjs`；
- 浏览器：`frontend/scripts/batch26-single-port-acceptance.mjs`、`frontend/scripts/batch25-live-search.mjs`。
