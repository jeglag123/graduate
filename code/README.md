# 文脉 Research Atlas：代码与运行说明

## 当前状态

当前阶段、批次和验证数字以根目录 [项目当前状态](../doc/PROJECT_STATUS.md) 为准。FastAPI 是主后端，`frontend/` 是 React 主工作台；旧 `app.py` 仅作为 Streamlit legacy 入口保留，不再作为主界面验收目标。活动检索来源固定为 Crossref、OpenAlex、arXiv，Semantic Scholar 只保留旧结果展示兼容。

当前能力：

- 研究主题、起止年份、三源选择和每源上限；
- 字段级中文校验、任务创建、轮询、取消、超时和结果恢复；
- 逐源 `success/empty/failed/cancelled/timed_out` 状态和耗时；
- 默认论文质量门：过滤封面、目录、编委会、前页、索引、ISBN 页和出版社说明等非研究记录；
- `quality_report` 汇总逐源抓取/保留/过滤数量、原因、真实耗时和可重试状态；
- 从全部 `source_records` 使用真实作者字段补全去重论文，不用来源名、期刊或出版社伪造作者；
- 稀疏但真实的研究论文保留，并通过 `authors_available`、`metadata_completeness` 和 `quality_flags` 标注；
- OpenAlex 使用稳定 User-Agent 和服务端 `OPENALEX_MAILTO` 加入礼貌池，邮箱不进入日志、响应或前端；
- `GET /api/capabilities` 只提供 OpenAlex mailto 布尔状态和 Crossref/OpenAlex/arXiv 三个实际注册的 `sources`；
- 三源启动默认错峰 250ms，最多新增约 0.5 秒调度开销，并继续受任务总 deadline 约束；
- 429 来源统一返回 `error_code=rate_limited` 和 `retryable=true`，前端给出中文恢复提示；
- 部分成功保持 `partial`；全部来源均限流时任务级错误仍为 `rate_limited`，页面显示“上游限流”而不是“检索失败”；
- 本地 fixture 离线 demo；
- 概览、趋势、关键词、引用、选题和论文六个结果视图；
- Recharts 趋势/关键词/来源健康图，以及 `d3-force` 确定性布局的可键盘操作 SVG 网络；
- 关键词网络最多展示 16 个节点和 24 条高权重边，引用网络最多展示 16 个节点和 36 条有向边；节点大小按连接度/中心性映射，悬停或选择会高亮邻域；
- 关键词节点使用青绿、琥珀、蓝、珊瑚和灰色区分稳定、上升、新兴、下降与数据不足；引用图保留箭头、自环、节点详情和可访问关系表；
- 趋势图使用渐变、完整年份轴和缺失年份断点；来源健康图同时显示成功、空结果、失败与质量过滤状态；
- 引用未匹配诊断将原始代码翻译为中文解释，并给出扩大返回上限或增加活动来源的恢复建议；
- 论文详情抽屉、DOI 外链、Markdown/CSV 报告；
- 空作者在列表与代表论文中省略作者行，详情只显示一次“作者字段未收录”；
- 论文清单显示元数据完整度，支持年份、来源、最低被引、完整度筛选及引用/年份/完整度/题名排序；
- 作者与期刊排行只聚合当前结果返回的实体，空值不显示，点击后收敛到对应论文清单；
- 部分来源失败时只重试失败来源，合并父任务已成功论文、引用和来源状态；
- `job/view` 分享链接恢复任务与当前分析视图，趋势、来源、关键词、引用和选题支持当前数据 CSV；
- 高级设置可显式包含低质量记录，默认继续由质量门过滤；
- 失败来源在任务进度、结果 JSON 和重试快照中统一保留 `error_code`；
- 六类视图 ID、任务状态判断、论文元数据/集合和网络布局均已拆成单一职责模块；
- 受限网络结构化错误 `network_restricted` 和前端恢复路径；
- 导入 `web.app` 不修改任务状态；ASGI lifespan 启动时执行恢复、孤儿结果清理和任务保留策略；
- 活跃 jobId 刷新恢复、新建检索前取消旧任务、最近查询恢复任务；
- canonical `graphs` 结果契约、论文/关键词默认限量和明确总数；
- 强制刷新、总超时和质量门开关；
- 1440×900、768×1024、390×844 全页面滚动 DOM 检查、键盘/ARIA 和实际截图验收。
- 任务/结果/概览/CSV 统一三阶段计数；公开结果只引用已返回论文。
- 作者疑似链接使用候选桶和协作式截止时间；2,000/5,000 作者约 0.022/0.059 秒。
- 三源分页、重试、退避前检查绝对 deadline；轮询、结果、恢复、下载各自 retry。
- 前后端 CSV 公式注入防护；390px SVG 节点最小命中框实测 52.62×48.57px。
- FastAPI 同时服务 `web/static/dist` 与 `/api`；根路径、SPA 深链、静态资源均返回 200。
- `start.ps1` 默认自动构建过期前端、健康检查并只保留 `http://127.0.0.1:8000`。
- 结果六 Tab 单行滚动，来源健康容器查询折叠，1024/1160/1280 不再受双列挤压。
- 部分来源完成、上游限流和终态检索失败使用互斥文案；来源徽标优先显示“上游限流”；重试按钮只随失败来源出现。
- 来源健康紧凑显示 OpenAlex mailto 是否配置；旧 `semantic_scholar` 行只显示“已停用来源（历史记录）”。
- `direction_recommendations` 输出 `emerging`、`bridging`、`foundational` 三类方向，包含趋势/中心性/引用证据、代表论文、相关论文、线索强度和数据边界；
- 相关论文按关键词重叠、关键词图邻接、引用支持、年份和元数据完整度稳定排序，排除代表论文、重复 `paper_id` 与重复 DOI，并为每篇给出匹配原因；
- 选题页升级为“方向发现”，三个方向分组在 1024/1160/1440 与移动端无页面溢出；卡片可展开证据并筛选到论文视图。
- 论文清单默认 20 条并支持每页 20/50/100；关键词默认 30 条、引用边默认 12 条、核心论文默认 6 条，统一显示当前显示/总数并提供加载更多。
- 方向待办保存到 `localStorage`，以 `jobId + directionId` 去重；刷新后可从“待办”面板打开原分析、跳转论文范围、移除或清空。
- 方向范围论文默认按相关度排序：关键词重叠 30%、题名/摘要命中 15%、关键词图邻接 15%、引用支持 15%、年份新近度 10%、元数据完整度 15%；显示 0–1 相对分数，不解释为概率。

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
- `web/job_runner.py`：在线三源执行、离线 fixture 执行和 fetcher 参数适配；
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

依赖由 `package-lock.json` 固定。当前验证组合为 Python 3.12.1、FastAPI 0.167.0、Uvicorn 0.49.0、Pydantic 2.12.5、pytest 9.1.1、Node.js 22.14.0、npm 10.9.2、React 19.3、Vite 8.4、Tailwind CSS 4.3、TypeScript 7、lucide-react 1.90、Recharts 3.11、d3-force 3.0 和 `@types/d3-force` 3.0。

## 单端口生产运行

推荐入口：

```powershell
cd code
$env:OPENALEX_MAILTO = "your-contact@example.com"
# Windows 系统代理路径触发 OpenAlex 429 时，可绕过学术 API 代理
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

脚本行为：

- 比较 `frontend/src`、配置和锁文件与 `web/static/dist/index.html` 的修改时间；
- 构建缺失或过期时自动执行 `npm run build`；
- 检测 8000 端口是否已有健康 FastAPI；
- 必要时在隐藏进程中启动 Uvicorn，日志写入 `code/.runtime/`；
- 等待 `/api/health` 返回 `status=ok`、`service=wenmai-api`、`runtime=production` 和当前版本 `batch-32`；
- 缺少 `runtime`、`runtime=acceptance` 或版本不一致时拒绝复用；
- 只启动 FastAPI 8000，由它直接返回 React 构建产物与 API；
- 8000 被旧版本、验收服务或其他进程占用时，脚本输出 PID/命令并拒绝覆盖；
- 最终唯一入口：`http://127.0.0.1:8000`。

只启动后端：

```powershell
cd code
.\start-backend.ps1
```

热重载后端：

```powershell
.\start-backend.ps1 -Reload
```

仅开发模式：

```powershell
cd code
.\start.ps1 -Dev -SkipInstall
```

- Vite：`http://127.0.0.1:5173`；
- 该地址只用于热更新，不是最终入口；
- `-StopBackendOnExit` 只控制开发会话退出时是否停止后端。

## 手动生产构建

```powershell
cd code/frontend
npm run typecheck
npm run build
cd ..
python -m uvicorn web.app:app --host 127.0.0.1 --port 8000
```

构建输出固定为 `web/static/dist/`，由 `.gitignore` 排除。FastAPI 只对 SPA 路由执行 fallback；未知 API 和缺失 `/assets/*` 均返回 404。

## Web API

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/health` | 服务健康状态，当前版本 `batch-32`，并返回 `runtime` |
| `GET` | `/api/capabilities` | OpenAlex mailto 状态和三个实际注册来源 |
| `POST` | `/api/search` | 创建后台检索任务 |
| `GET` | `/api/jobs/{job_id}` | 轮询任务、逐源进度、耗时和错误 |
| `POST` | `/api/jobs/{job_id}/cancel` | 取消等待中的任务 |
| `POST` | `/api/jobs/{job_id}/retry-failed` | 仅重试已结束父任务的失败来源 |
| `GET` | `/api/jobs/{job_id}/result` | 获取完成或部分失败结果 |
| `POST` | `/api/demo` | 创建本地 fixture 离线任务 |
| `GET` | `/api/jobs/{job_id}/report?format=md\|csv` | 下载报告 |

检索请求：

```json
{
  "topic": "microservice reliability",
  "start_year": 2020,
  "end_year": 2026,
  "sources": ["crossref", "openalex", "arxiv"],
  "limit_per_source": 20,
  "timeout_seconds": 30,
  "force_refresh": false,
  "include_low_quality": false
}
```

`include_low_quality` 默认 `false`；React 高级设置中的“包含低质量记录”可显式开启。

任务状态：

```text
queued / running / completed / partial / failed / cancelled / timed_out
```

任务状态说明：

- 来源失败或任一分析组件写入 `diagnostics.errors` 时，任务状态为 `partial`；
- `web.app` 模块导入只创建 app，不恢复或改写任务；
- ASGI lifespan 启动时把中断的活动任务标记失败、删除无终态记录引用的孤儿结果，并默认清理 30 天前或超过最近 100 条之外的终态任务；
- 结果 JSON 只保留 canonical `graphs.keywords` / `graphs.citations`，不再输出顶层重复图字段。
- 结果 JSON 增加 `direction_recommendations`，并在 `diagnostics.direction_readiness_messages` 中说明方向候选或数据缺口。

来源状态：

```text
queued / running / success / empty / failed / cancelled / timed_out
```

逐源进度新增：

```json
{
  "fetched_count": 60,
  "quality_retained_count": 41,
  "deduplicated_count": 34,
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
- `src/features/topics/DirectionCard.tsx`、`DirectionRelatedPapers.tsx`：方向证据、代表/相关论文与筛选入口；
- `src/lib/directionScope.ts`：方向到论文视图的稳定论文范围与关键词范围；
- `src/features/papers/PaperFilters.tsx`、`PaperRankings.tsx`、`PaperMetadataBadge.tsx`：论文筛选、当前结果排行和完整度状态；
- `src/lib/paperMetadata.ts`、`paperCollection.ts`：单项论文展示/完整度与集合筛选/排序/排行；
- `src/lib/analysisViewIds.ts`、`jobState.ts`、`workspaceErrors.ts`：视图 ID、状态判断和恢复错误单一入口；
- `src/features/papers/PaperDetailContent.tsx`、`PaperMetadataCompleteness.tsx`：详情字段和五项完整度清单；
- `src/charts/`：Recharts 图表、共享 token 和轻量 SVG 网络；
- `src/charts/network/`：确定性 `d3-force` 编排、几何/初始位置、标签避让、边筛选、节点/边/图例渲染和邻接高亮；
- `src/lib/diagnostics.ts`：引用未匹配诊断的中文解释与恢复建议；
- `src/styles/index.css`：设计 token、焦点、安全区、网络图和响应式细节。

工作台会在 `localStorage` 保存活跃 jobId，刷新后恢复任务；最近查询中的任务可直接恢复。提交新检索或点击“新建检索”前，会先结束当前任务，避免静默丢失后台状态。

## 离线演示与真实网络

离线演示使用 `tests/fixtures/sample_papers.json` 和 `sample_citations.json`，经过与在线检索相同的去重、作者/期刊对齐、关键词、趋势、图和选题分析，不访问外部学术 API。

Batch 29 通过正式单端口 `http://127.0.0.1:8000` 实际检索 `software testing`（2021-2026，每源 5 条）：

- 任务 `9b8a7bdbf30e4cc097ac4f38029a93c7`：`completed`，去重后 14 篇；
- Crossref、OpenAlex、arXiv 各成功 5 条；
- 页面、能力接口和结果 JSON 均不再包含 Semantic Scholar 行或对应 429；
- 方向结果为 6 个，覆盖新兴、交叉、基础三类；相关论文 25 条；桌面和 390px 均完成展开证据、DOI 和论文范围跳转。

网络验证：设置 `NO_PROXY` 后，Crossref、OpenAlex、arXiv 的正式执行器均返回 200；OpenAlex mailto 仍作为可选礼貌池配置保留。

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
npm test -> 64 passed
npm run typecheck -> exit 0
npm run build -> exit 0
python -m pytest -> 575 passed, 1 Starlette deprecation warning
python -m compileall src web app.py -> exit 0
```

`tests/test_batch19_quality.py` 覆盖 19 条 IEEE Computer Society 前页、ISBN 页、真实缺作者论文保留、多来源作者补全、质量报告、真实计时和可重试状态。其余 Web/前端测试继续覆盖任务、报告、分析视图和交互契约。

Batch 20 的 `frontend/tests/ui-contracts.test.mjs` 契约覆盖固定 tick 布局、高权重边上限、引用自环、双向邻接高亮、移动标签避让、诊断中文翻译和空引用恢复建议。Batch 21 继续增加可空作者、列表/代表论文无占位、五项详情完整度、空值排行过滤、筛选排序和 40px 控件测试，前端共 22 项。

Batch 22-23 将前端契约扩展到 32 项，新增失败来源重试、分享链接恢复、当前数据 CSV、低质量开关、视图 ID、任务状态和结构化工作区错误。`tests/test_batch23_contracts.py` 额外验证部分失败结果保留 `error_code`。

Batch 24 新增 `tests/test_batch24_contracts.py`，覆盖质量门证据组合、三阶段计数、501 篇公开边界、快照缺失、CSV 公式、活动 Adapter deadline 和作者 2,000/5,000 性能；前端契约扩展到 39 项，新增 retry action、URL 保留、身份待核验组、quality flags 和 SVG 命中区。

Batch 25 新增 `tests/test_batch25_contracts.py`，覆盖验收端口拒绝、占用检测、`runtime` 身份、活动来源 capabilities、验收服务识别和 `rate_limited` 契约。

Batch 26 新增 `tests/test_batch26_contracts.py`，覆盖 FastAPI 根路径/深链/静态资源、单端口启动默认模式、Vite 仅开发模式和前端版本。

Batch 27 新增 `tests/test_batch27_contracts.py`，覆盖 OpenAlex mailto/User-Agent、能力状态不泄露邮箱、错误脱敏、适配器级 `rate_limited`、全限流任务级错误和三源错峰。

Batch 28 新增 `tests/test_batch28_recommendations.py`，覆盖三类方向证据、相关论文排序/理由/去重、引用图缺失、数据不足、稳定排序、API 形状与 raw/Key 边界；前端新增方向分组、证据展开、相关 DOI 和论文范围筛选契约，前端共 51 项。

Batch 29 新增 `tests/test_batch29_contracts.py`，覆盖三源注册、适配器文件删除、旧来源请求拒绝、历史来源 `retired` 标记、失败来源重试过滤、能力接口和版本契约；前端新增三源选择器、历史停用文案和重试排除契约，前端共 54 项。

Batch 30 新增 `tests/test_batch30_contracts.py` 和启动脚本回归，覆盖严格生产健康身份、重试合并来源展示、501 篇 venue 平均被引、方向空卡片与 readiness、代表论文间引用边、单来源绝对 deadline、缺失静态资源 404 和紧凑重试快照；前端新增合并来源健康与“本次仅重试”契约，前端共 55 项。

Batch 31 扩展 `frontend/tests/ui-contracts.test.mjs` 到 64 项，覆盖论文/关键词/引用/核心论文默认数量、加载更多、当前显示/总数、待办 localStorage 持久化与去重、方向相关度六项公式、重复 DOI 排除、稳定排序、待办面板链接、方向 URL scope 和导航入口；`tests/test_frontend_build.py` 继续约束所有 TSX 不超过 380 行。

浏览器/API 验收可用假 fetcher 重跑：

```powershell
cd code
python scripts\batch23_acceptance_server.py --port 8043

cd frontend
npm run acceptance:browser
```

假 fetcher 服务硬禁用 8000/5173；默认 8043，目标端口被占用时在 Uvicorn 启动前退出。浏览器验收还会读取 `/api/health.runtime`，不是 `acceptance` 就拒绝执行。脚本验证部分来源失败、retry-failed、成功合并、两类 409、分享链接恢复、轮询/结果/恢复/下载 retry、CSV、低质量 flags 和 SVG 触控目标，并生成三视口截图与 DOM 报告。

单端口生产矩阵：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
npm run acceptance:batch31
```

覆盖 `1440×900`、`1280×800`、`1160×800`、`1024×768`、`768×1024`、`390×844` 与六个结果视图，并检查待办刷新恢复、方向相关度排序和 390px 面板边界。Batch 31 报告和截图：

`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31\`

真实浏览器检索：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
npm run acceptance:live-search
```

输出报告与截图：

`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31-live\`

视觉截图：

- Batch 20：`C:\Users\JJ\.codex\visualizations\2026\12\11\01a26397-6d47-7163-a085-5054820c07b1\batch20\`
- Batch 21：`C:\Users\JJ\.codex\visualizations\2026\12\11\01a26397-6d47-7163-a085-5054820c07b1\batch21\`，包含桌面论文视图、390px 筛选、排行和论文卡片截图。
- Batch 25 真实检索：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a269df-250b-75f1-8edb-d312e18a26a6\batch25-live\`
- Batch 24：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a2695e-9565-79b3-ad0e-d2bb27458dcc\batch24\` 与 `batch24-vite\`。
- Batch 26：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a269fc-ac4a-7342-9187-dece343dd801\batch26\`
- Batch 27 真实检索：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26a2e-68cb-7110-8bc3-9d7c02d4c878\batch27-live\`
- Batch 28 方向验收：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28\`
- Batch 28 真实检索：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28-live\`
- Batch 30 重试矩阵：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-retry\`
- Batch 30 真实检索：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-live\`
- Batch 31 单端口验收：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31\`
- Batch 31 真实检索：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31-live\`

## 已知限制

- 外部学术 API 受网络策略、限流和字段漂移影响；OpenAlex 对部分代理出口仍可能返回较长 `Retry-After`，页面会保留结构化来源错误。
- 任务执行器是单进程线程池，多进程部署需要共享队列和跨进程存储锁。
- 取消后不再发起新页、新请求或新退避；已经进入操作系统的单个 HTTP 请求仍可能运行到自身超时。
- `Author.aliases` 目前保留空列表，尚未做跨来源别名归并；同名/近似作者仍以疑似链接表达，避免误合并。
- 结果 JSON 默认只返回前 500 篇论文和前 200 个关键词；报告导出仍使用完整 PipelineResult。
- 真实引用图在小样本下可能只有少量边，引用表“加载更多 12 条”由组件夹具覆盖；不能据此推断所有查询都有足够引用覆盖。
- 构建产物不提交，FastAPI 只有在 `npm run build` 后才能服务生产 SPA。
