# 文脉 Research Atlas：代码与运行说明

## 当前状态

Batch 1-19 和最终统一修复已完成。FastAPI 是主后端，`frontend/` 是 React 主工作台；旧 `app.py` 仅作为 Streamlit legacy 入口保留，不再作为主界面验收目标。

当前能力：

- 研究主题、起止年份、四源选择和每源上限；
- 字段级中文校验、任务创建、轮询、取消、超时和结果恢复；
- 逐源 `success/empty/failed/cancelled/timed_out` 状态和耗时；
- 默认论文质量门：过滤封面、目录、编委会、前页、索引、ISBN 页和出版社说明等非研究记录；
- `quality_report` 汇总逐源抓取/保留/过滤数量、原因、真实耗时和可重试状态；
- 从全部 `source_records` 使用真实作者字段补全去重论文，不用来源名、期刊或出版社伪造作者；
- 稀疏但真实的研究论文保留，并通过 `authors_available`、`metadata_completeness` 和 `quality_flags` 标注；
- Semantic Scholar 429 优先遵循 `Retry-After`，否则使用带抖动的指数退避并自动重试一次；
- `GET /api/capabilities` 提供 Key 配置状态和匿名限流提示，不返回 Key；
- 本地 fixture 离线 demo；
- 概览、趋势、关键词、引用、选题和论文六个结果视图；
- Recharts 趋势/关键词/来源健康图，以及可键盘操作的轻量 SVG 网络；
- 论文详情抽屉、DOI 外链、Markdown/CSV 报告；
- 受限网络结构化错误 `network_restricted` 和前端恢复路径；
- 导入 `web.app` 不修改任务状态；ASGI lifespan 启动时执行恢复、孤儿结果清理和任务保留策略；
- 活跃 jobId 刷新恢复、新建检索前取消旧任务、最近查询恢复任务；
- canonical `graphs` 结果契约、论文/关键词默认限量和明确总数；
- 强制刷新、总超时、Semantic Scholar `include_references` 成本开关；
- 1440×900、768×1024、390×844 关键页面响应式检查。

## 目录

```text
code/
├── start.ps1
├── start-backend.ps1
├── scripts/health.ps1
├── app.py
├── requirements.txt
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.ts
│   └── src/
├── web/
│   ├── app.py
│   ├── jobs.py
│   ├── job_models.py
│   ├── job_store.py
│   ├── job_runner.py
│   ├── schemas.py
│   ├── serializers.py
│   └── static/dist/
├── src/
└── tests/
```

## 任务模块拆分

`web.jobs` 保留公共导入兼容：

```python
from web.jobs import JobManager, PipelineRunner
```

内部职责：

- `web/job_models.py`：状态常量、任务记录、逐源进度、执行上下文、生命周期和错误分类；
- `web/job_store.py`：任务 JSON、结果 JSON、报告目录和原子写入；
- `web/job_runner.py`：在线四源执行、离线 fixture 执行和 fetcher 参数适配；
- `web/jobs.py`：创建、线程池调度、取消、超时、恢复、结果与报告收尾。

`JobRecord`、`SourceProgressState`、`JobStore` 等也可继续从 `web.jobs` 导入。

## 安装

要求 Python 3.11+、Node.js 22+ 和 npm。

```powershell
cd code
python -m pip install -r requirements.txt

cd frontend
npm ci
```

依赖由 `package-lock.json` 固定。当前验证组合为 Python 3.12.1、FastAPI 0.167.0、Uvicorn 0.49.0、Pydantic 2.12.5、pytest 9.1.1、Node.js 22.14.0、npm 10.9.2、React 19.3、Vite 8.4、Tailwind CSS 4.3、TypeScript 7、lucide-react 1.90 和 Recharts 3.11。

## 开发运行

推荐入口：

```powershell
cd code
.\start.ps1 -SkipInstall
```

脚本行为：

- 检测 8000 端口是否已有健康 FastAPI；
- 必要时在隐藏进程中启动 Uvicorn，日志写入 `code/.runtime/`；
- 等待 `/api/health` 通过后再启动 Vite；
- 前台启动 `http://127.0.0.1:5173`；
- 健康检查必须同时满足 `status=ok` 和 `service=wenmai-api`；
- 退出时默认保留由脚本启动的后端，避免强杀运行中的任务；使用 `-StopBackendOnExit` 可改为退出即停止。

只启动后端：

```powershell
cd code
.\start-backend.ps1
```

热重载后端：

```powershell
.\start-backend.ps1 -Reload
```

## 生产构建

```powershell
cd code
.\start.ps1 -ServeBuilt -Build
```

也可以手动执行：

```powershell
cd code/frontend
npm run typecheck
npm run build
cd ..
python -m uvicorn web.app:app --host 127.0.0.1 --port 8000
```

构建输出固定为 `web/static/dist/`，由 `.gitignore` 排除。FastAPI 对非 `/api` 路径执行 SPA fallback；未知 API 返回 JSON 404。

## Web API

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/health` | 服务健康状态，当前版本 `batch-19` |
| `GET` | `/api/capabilities` | Semantic Scholar Key 状态、推荐上限和匿名限流提示 |
| `POST` | `/api/search` | 创建后台检索任务 |
| `GET` | `/api/jobs/{job_id}` | 轮询任务、逐源进度、耗时和错误 |
| `POST` | `/api/jobs/{job_id}/cancel` | 取消等待中的任务 |
| `GET` | `/api/jobs/{job_id}/result` | 获取完成或部分失败结果 |
| `POST` | `/api/demo` | 创建本地 fixture 离线任务 |
| `GET` | `/api/jobs/{job_id}/report?format=md\|csv` | 下载报告 |

检索请求：

```json
{
  "topic": "microservice reliability",
  "start_year": 2020,
  "end_year": 2026,
  "sources": ["crossref", "openalex", "semantic_scholar", "arxiv"],
  "limit_per_source": 20,
  "timeout_seconds": 30,
  "force_refresh": false,
  "include_references": true,
  "include_low_quality": false
}
```

`include_low_quality` 默认 `false`，仅作为后续“包含低质量记录”高级选项的后端入口，当前主界面不暴露。

任务状态：

```text
queued / running / completed / partial / failed / cancelled / timed_out
```

任务状态说明：

- 来源失败或任一分析组件写入 `diagnostics.errors` 时，任务状态为 `partial`；
- `web.app` 模块导入只创建 app，不恢复或改写任务；
- ASGI lifespan 启动时把中断的活动任务标记失败、删除无终态记录引用的孤儿结果，并默认清理 30 天前或超过最近 100 条之外的终态任务；
- 结果 JSON 只保留 canonical `graphs.keywords` / `graphs.citations`，不再输出顶层重复图字段。

来源状态：

```text
queued / running / success / empty / failed / cancelled / timed_out
```

逐源进度新增：

```json
{
  "paper_count": 41,
  "retained_count": 41,
  "filtered_count": 19,
  "filter_reasons": {
    "ieee_computer_society_front_matter": 19
  },
  "elapsed_ms": 842.371,
  "retryable": false,
  "error_code": "network_restricted",
  "error": "当前环境限制了外部学术 API 的网络访问。请在普通 PowerShell 中从仓库根目录运行 code\\start.ps1；如果系统仍拦截套接字，请使用离线 demo 完成功能验收。"
}
```

全失败时任务错误同样使用 `code=network_restricted`。原始 WinError 堆栈不会出现在公开响应中。

## 前端结构

- `src/api/client.ts`：JSON 请求、报告下载和中文错误解析；
- `src/hooks/useWorkspace.ts`：创建、轮询、取消、结果加载和结构化错误映射；
- `src/features/search/`：检索表单、来源选择、来源健康和最近查询；
- `src/features/jobs/`：任务整体/逐源进度和取消；
- `src/features/results/`：结果头部、视图 Tab、导出和装配；
- `src/features/overview|trends|keywords|citations|topics|papers/`：六类视图；
- `src/charts/`：Recharts 图表、共享 token 和轻量 SVG 网络；
- `src/styles/index.css`：设计 token、焦点、安全区、网络图和响应式细节。

工作台会在 `localStorage` 保存活跃 jobId，刷新后恢复任务；最近查询中的任务可直接恢复。提交新检索或点击“新建检索”前，会先结束当前任务，避免静默丢失后台状态。

## 离线演示与网络限制

离线演示使用 `tests/fixtures/sample_papers.json` 和 `sample_citations.json`，经过与在线检索相同的去重、作者/期刊对齐、关键词、趋势、图和选题分析，不访问外部学术 API。

当前执行环境的真实 Crossref 小样本仍返回 `WinError 10013`。本批没有把真实联网失败伪报为成功；离线 demo 已完成全链路验证。

## 测试

```powershell
cd code/frontend
npm ci
npm test
npm run typecheck
npm run build

cd ..
python -m pytest
python -m compileall src web app.py

cd ..
git diff --check
```

当前结果：

```text
npm test -> 9 passed
npm run typecheck -> exit 0
npm run build -> exit 0
python -m pytest -> 578 passed, 1 Starlette deprecation warning
python -m compileall src web app.py -> exit 0
```

`tests/test_batch19_quality.py` 覆盖 19 条 IEEE Computer Society 前页、ISBN 页、真实缺作者论文保留、多来源作者补全、质量报告、真实计时、可重试状态、S2 429 单次重试/抖动、capabilities 不泄露 Key、API/旧结果契约和 Batch 22 参数。其余 Web/前端测试继续覆盖任务、报告、分析视图和交互契约。

## 已知限制

- 外部学术 API 受网络策略、限流和字段漂移影响；当前环境仍出现 WinError 10013。
- 任务执行器是单进程线程池，多进程部署需要共享队列和跨进程存储锁。
- 取消会结束应用层等待，底层 HTTP 请求可能运行到自身超时。
- `Author.aliases` 目前保留空列表，尚未做跨来源别名归并；同名/近似作者仍以疑似链接表达，避免误合并。
- 结果 JSON 默认只返回前 500 篇论文和前 200 个关键词；报告导出仍使用完整 PipelineResult。
- 768px 的检索页和概览已有截图；停止额外视觉探索后，未补齐 768px 六类分析视图的逐页截图。
- 构建产物不提交，FastAPI 只有在 `npm run build` 后才能服务生产 SPA。
