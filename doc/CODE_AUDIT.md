# 代码结构与运行入口审计

## Batch 32 最终审查遗留修复审计

**审计日期：** 2026-12-13

**修复基线：** `6a0dd8e`

**范围：** 持久化公开结果窗口、重试合并来源口径、direction 任务隔离、方向锚点自动展开、构建占位文件、引用候选边计数和历史空来源兼容。

### 结论

- `web/serializers.py` 新增统一的完整公开上限对象；持久化结果恢复时先限制论文/关键词，再在论文 ID 交集过滤后截断作者 500、期刊 200、关键词 200、引用 1000、关键词图 200 节点/1000 边、引用图 500 节点/1000 边。`limits` 不再缩成两个字段。
- `frontend/src/lib/jobState.ts` 统一“结果来源优先、空结果来源回退任务来源”的口径；头部完成来源数与来源健康共同读取合并后的来源数组，父任务成功、重试子任务失败时不再显示 0 个来源完成。
- direction URL 只对匹配 job 生效；job 变化或无 job 时删除 direction。论文范围恢复还校验 URL job 与当前结果 job，避免同名方向跨任务误套用。
- `DirectionCard` 根节点使用稳定方向锚点，hash/hashchange 命中时展开 details；待办抽屉中的导航链接先关闭抽屉，避免 `#root` 保持 inert。
- 引用表的候选边总数改为结果引用图的真实边数，而不是当前选中节点子集的可核查表边数。
- `ensure-dist-gitkeep.mjs` 从 Git HEAD 精确恢复 `.gitkeep` 字节；源码包无 Git 时保留换行占位回退。构建不再改变跟踪内容。

### 冗余检查

- `python -m pyflakes src web app.py tests/test_batch32_contracts.py`：无输出。
- `python -m vulture src web app.py --min-confidence 80`：无输出。
- 未发现可安全删除的 Python 生产模块或前端生产文件；本批只清理了已证明造成边界错误的分支与状态口径，没有进行跨模块重构。
- `DirectionTodoPanel` 与 `DirectionCard` 的锚点职责保持分离：前者只生成目标 URL，后者负责根锚点和展开交互，避免页面级滚动逻辑进入待办数据层。
- `useWorkspace.clearWorkspace` 当前只由 `startNewSearch` 使用，但属于现有控制器公开契约；删除会扩大 hook API 变更面，本轮保留。

### 保留及原因

| 文件 | 当前行数级别 | 保留原因 |
|---|---:|---|
| `src/analysis/direction_recommendation.py` | 1738 | 方向筛选、相关论文评分、解释和稳定排序高度耦合，已有独立测试覆盖；本批不拆算法 |
| `web/serializers.py` | 1187 | 承载公开 JSON、旧结果升级、重试快照和多种窗口边界；拆分会同时影响持久化兼容与 API 契约 |
| `web/jobs.py` | 756 | 锁、线程池、取消、超时、恢复和持久化共享事务边界 |
| `web/job_runner.py` | 747 | 三源执行、重试合并、质量报告与 pipeline 接线集中在同一运行上下文 |
| `frontend/src/hooks/useWorkspace.ts` | 511 | 任务轮询、恢复、取消、结果加载和 URL 会话状态机；当前没有独立样式或展示职责 |
| `src/visualization/charts.py` | 702 | Streamlit legacy 图表路径，等待明确下线批次整体移除 |

### 验证

- Python：577 passed，1 个既有 Starlette/httpx 弃用警告；
- 前端：69 passed；typecheck、build 通过；
- 构建后 `.gitkeep` 与 HEAD blob 一致，不产生额外跟踪改动；
- 正式 8000 demo：六档视口 × 六视图 36 项通过，7 张截图，控制台错误为 0；
- 正式 8000 真实三源：任务 `31d22e832be6446b850123879f72b7fe`，三源各 20 条，48 篇去重论文；

## Batch 30 最终审查遗留修复审计

**审计日期：** 2026-12-13

**修复基线：** `995e729`

**范围：** 正式健康身份、重试来源展示、公开结果窗口、方向证据、单来源绝对 deadline、静态资源回退和重试快照体积。

### 结论

- `scripts/health.ps1` 不再把缺少 `runtime` 的响应视为生产服务；`start.ps1` 与 `start-backend.ps1` 共享严格身份检查，版本统一为 `batch-30`。
- 重试子任务仍在任务记录中只保存本次请求来源，但结果态前端通过 `sourceHealthRows(job, result)` 优先使用合并后的 `result.sources`；来源 CSV 同源，避免“结果两源、健康一源”的双口径。
- `web/serializers.py` 在公开论文窗口上重算 venue 平均被引、过滤零代表论文方向并重建 readiness；持久化旧结果经 `normalize_result_payload()` 时走同一套边界函数。
- `direction_recommendation.py` 的 `citation_edge_support` 只统计代表论文内部边，单端点 incident edge 不再计入该指标。
- `web/job_runner.py` 将来源级 `DeadlineExceededError` 转为 `timed_out`，保留其他成功来源并进入部分结果；未完成来源可在手工 retry-failed 中再次请求。
- `web/app.py` 对 `/assets/*` 和已知静态扩展名缺失返回 `asset_not_found` 404，SPA 路由才回退 `index.html`。
- `serialize_retry_snapshot()` 移除论文 `raw` 与 `source_records`，仅保留重试合并所需分析字段。

### 验证

- 新增 `tests/test_batch30_contracts.py`，先观察到 venue、方向、引用边、deadline、静态资源、快照 6 项失败；补充旧结果恢复和 deadline 错误文案后继续转绿。
- `tests/test_start_scripts.py` 新增缺失 runtime 与 `start-backend.ps1` 当前生产身份复用测试；首次观察到缺失 runtime 被接受、`start-backend.ps1` 仍为 `batch-28`。
- 前端新增合并来源健康与“本次仅重试 OpenAlex”契约；首次失败为 `sourceHealthRows is not a function`。
- 浏览器验收新增重试后合并来源、scope 文案和来源 CSV 断言。

## Batch 29 三源运行结构审计

**审计日期：** 2026-12-13

**基线：** `a38497c`

- 活动来源只在 `src/models/__init__.py` 定义一次：`SUPPORTED_SOURCES=("crossref","openalex","arxiv")`；模型、Web schema、aggregator、PipelineRunner 和旧 Streamlit 入口共同复用该顺序。
- 删除 `src/apis/semantic_scholar.py` 与 `tests/test_semantic_scholar.py`；`src/apis/__init__.py`、aggregator、normalizer、author align、quality 和 legacy chart 不再导入或映射该适配器。
- `web/schemas.SearchRequest` 只接受活动来源，旧 `semantic_scholar_api_key` 字段因 `extra="forbid"` 被拒绝；`/api/capabilities` 只保留 OpenAlex mailto 布尔状态和三源列表。
- `RETIRED_SOURCES` 与 `is_retired_source()` 只承担旧任务/旧结果兼容；来源进度、结果来源和旧结果规范化都写入 `retired`，前端据此显示“已停用来源（历史记录）”。
- `JobManager.retry_failed()` 只收集 `SUPPORTED_SOURCES` 中的失败来源；仅有历史失败来源时返回 `retry_unavailable`，混合失败时不会创建已停用执行器请求。
- 前端 `SourceDefinition` 拆成活动注册表和单个历史展示定义；搜索表单、来源选择器、状态图表只使用活动三源，历史行由专用文案与中性徽标处理。
- 离线 fixture 删除旧来源记录及其关联引用，demo 默认来源、报告和来源 CSV 与在线三源路径一致。
- OpenAlex 的稳定 User-Agent、可选 `OPENALEX_MAILTO` 和结构化限流错误未改变。

### 验证

- `python -m pytest`：563 passed，1 个既有 Starlette/httpx 弃用警告；
- `npm test`：54 passed；
- `npm run typecheck`、`npm run build`：exit 0；
- `python -m compileall src web app.py`：exit 0；
- `pyflakes`、`vulture`、`git diff --check`：通过；
- 正式 8000 真实三源小样本：15 条记录、14 篇去重论文，任务 `completed`；
- 六档视口 × 六视图通过，来源健康固定三行；390px 无页面横向溢出。

## Batch 28 方向推荐结构审计

**审计日期：** 2026-12-12

**基线：** `9099b14`

- `src/analysis/direction_recommendation.py` 独立承载方向输入规整、三类选择、稳定排序、相关论文评分和解释生成；`topic_suggestion.py` 保持旧单关键词线索兼容，不把两套权重混在一起。
- `src/pipeline.py` 只负责接线和组件错误隔离；方向失败不会吞掉趋势、关键词图、引用图或旧选题结果。
- `web/serializers.py` 对方向代表论文和相关论文再次执行公开论文边界过滤；嵌套证据只包含标准字段，不输出 `raw`。
- `frontend/src/features/topics/` 将方向页、方向卡片、相关论文和旧线索兼容拆开；`TopicsView.tsx` 不再承担长卡片细节。
- `frontend/src/lib/directionScope.ts` 集中构造方向论文范围；`PapersView.tsx` 只与该范围求交，排行、搜索和排序继续使用现有纯函数。
- TSX 文件均低于 350 行；文档收尾未引入新依赖。

## Batch 25 运行入口隔离审计

**审计日期：** 2026-12-12

**修复基线：** `ec33b50`

**范围：** 验收假 fetcher、正式 Uvicorn 启动、PowerShell health、API 身份能力、429 错误映射、浏览器验收脚本和真实检索脚本。

### 结论

根因不是 Adapter 丢失，而是运行入口错误：验收假服务在 8000 监听并复用了 `service=wenmai-api`，旧 health 只比较服务名，所以正式启动脚本和页面都没有识别出它只注册两源。Batch 25 将入口身份变成可测试契约，而不是继续依赖进程外的人工约定。

结构变化：

- `scripts/batch23_acceptance_server.py`：8000/5173 硬拒绝、默认 8043、启动前独占端口探测、非验收占用明确报错。
- `frontend/scripts/acceptanceTarget.mjs`：验收 URL 和 `/api/health.runtime` 双重守卫，禁止浏览器矩阵跑在正式后端。
- `web/app.py`、`web/schemas.py`：health 增加 `runtime`；capabilities 增加实际注册 `sources`。
- `web/job_runner.py`：`source_names` 从真实 fetcher 映射派生，不硬编码 four-source 成功。
- `scripts/health.ps1`、`start.ps1`、`start-backend.ps1`：精确校验生产身份和当前 `batch-28`，端口冲突输出 PID/命令；`start.ps1` 默认单端口并自动重建过期前端。
- `web/job_models.py`：429 从通用 `job_failed` 改为 `rate_limited` + `retryable=true`。
- `frontend/scripts/batch25-live-search.mjs`：真实浏览器小样本验收，保存逐源结构化结果和截图。

### 分类

| 模块 | 用途 | 结论 |
|---|---|---|
| `scripts/batch23_acceptance_server.py` | 确定性假 fetcher 服务 | 仅验收使用，保留并加硬隔离 |
| `frontend/scripts/batch23-acceptance.mjs` | 三视口失败恢复浏览器矩阵 | 仅验收使用，必须命中断言服务 |
| `frontend/scripts/acceptanceTarget.mjs` | 验收目标解析/身份守卫 | 验收专用，保留 |
| `frontend/scripts/batch25-live-search.mjs` | 正式四源真实检索证据 | 手工验收入口，保留 |
| `tests/test_batch25_contracts.py` | 端口、身份、能力、限流契约 | 自动化回归，保留 |
| `frontend/tests/acceptance-target.test.mjs` | 验收端口/身份守卫 | 自动化回归，保留 |

本批没有新增可安全删除的生产模块，也没有修改 Streamlit legacy 下线策略。

### 验证

- `python -m pytest`：622 passed，1 个既有 Starlette/httpx 弃用警告；
- `npm test`：43 passed；
- `npm run typecheck`、`npm run build`：exit 0；
- `python -m compileall src web app.py`：exit 0；
- 真实 5173 浏览器检索：10 篇，Crossref/arXiv 成功，OpenAlex/Semantic Scholar 为结构化 429；
- 8000 监听命令为 Uvicorn，不含 `acceptance_server`。

## Batch 24 最终审查修复审计

**审计日期：** 2026-12-12

**修复基线：** `d1c2ba2`

**范围：** 最终审查提出的 Critical、Important 与 Minor；四源 Adapter、作者对齐、质量门、Pipeline、任务生命周期、公开结果、CSV、React 恢复流程、排行、SVG 命中区和验收脚本。

## 结论

Batch 24 未发现可安全删除的新生产模块。本轮重点是把隐式行为改成可测试契约，并消除大结果集和失败恢复中的边界风险。

主要结构变化：

- 新增 `src/apis/deadline.py`，四源共用绝对 `deadline`、取消回调、请求超时裁剪和退避前检查。
- 作者疑似链接先按规范姓名、token、姓氏和首字母分桶，只比较候选桶；每 256 个作者或候选对执行协作式停止检查。
- 质量门将题名标记与真实证据分开判断；`placeholder_title` 成为独立 `quality_flag`。
- 公开结果在 500 篇论文、200 个关键词窗口内重新约束 citations、authors、venues、keywords、graphs 和 suggestion 代表论文；独立上限列入 `limits`，完整总数列入 `totals`。
- 统计字段统一为 `fetched_count`、`quality_retained_count`、`deduplicated_count`；`paper_count` 不再出现在任务/结果来源公开契约。
- 前端错误增加 `retryAction`，轮询、结果加载、分享恢复分别执行对应重试；下载失败在导出组件内独立重试。
- 移动网络节点增加透明 SVG 命中圆；390px 实测最小高度 48.57px、最小宽度 52.62px。

## 性能

作者疑似链接在同一 Windows/Python 环境测得：

| 作者数 | 耗时 | 疑似链接数 |
|---|---:|---:|
| 2,000 | 0.021894 秒 | 0 |
| 5,000 | 0.058513 秒 | 0 |

回归测试使用子进程 5 秒硬上限，防止未来退化为全量两两比较而拖慢测试套件。

## 验证

- `python -m pytest`：609 passed，1 个既有 Starlette/httpx 弃用警告；
- `npm test`：39 passed；
- `npm run typecheck`、`npm run build`：exit 0；
- `python -m compileall src web app.py`：exit 0；
- `python -m pyflakes src web tests/test_batch24_contracts.py`：exit 0；
- `python -m vulture src web app.py --min-confidence 80`：无输出；
- FastAPI 与 Vite 两个入口各完成 46 项浏览器检查、40 次截图断言（38 个唯一 PNG），三视口 DOM 扫描均通过。

真实外部学术 API 仍受当前网络策略影响；本批成功性证据来自 fake session、假 fetcher、本地 fixture 与浏览器自动化，不表示真实联网验收通过。

# Batch 23 代码结构与冗余审计

**审计日期：** 2026-12-12

**审计基线：** `9676eaa`（Batch 22 完成）

**实现提交：** `007c9fa`

**范围：** `code/src`、`code/web`、`code/app.py`、`code/frontend/src`、测试和验收脚本。

## 结论

Batch 23 没有发现可安全删除的 Python 生产模块。真正可删除的死代码集中在少量未被引用的辅助导出、重复标签和仅为历史兼容存在的 TypeScript 聚合文件；这些项目已删除。Streamlit 与 Plotly 目录仍处于 legacy 兼容路径，不是死代码，本轮保留。

本轮新增 1 项后端契约测试和 3 项前端契约测试，清理后完整验证为：

- `python -m pytest`：585 passed，1 个既有 Starlette/httpx 弃用警告；
- `npm test`：32 passed；
- `npm run typecheck`、`npm run build`：exit 0；
- `python -m compileall src web app.py`：exit 0；
- `python -m pyflakes src web app.py`：exit 0；
- `python -m vulture src web app.py --min-confidence 80`：无输出；
- `npx ts-prune --project tsconfig.json`：仅剩模块内部使用项，没有未引用的生产文件。

## 分类清单

### 仍被生产使用

| 模块 | 使用路径 | 结论 |
|---|---|---|
| `src/apis/*` | FastAPI `PipelineRunner` 与四源检索 | 保留 |
| `src/pipeline.py` | 在线、离线、失败来源重试 | 保留 |
| `src/analysis/*` | Pipeline 趋势、关键词、引用、选题 | 保留 |
| `src/processing/*` | 归一化、去重、作者/期刊、质量门 | 保留 |
| `web/job_models.py`、`job_store.py`、`job_runner.py`、`jobs.py` | FastAPI 后台任务生命周期 | 保留 |
| `web/schemas.py`、`serializers.py`、`web/app.py` | 请求校验、公开 JSON、API 路由 | 保留 |
| `frontend/src/App.tsx` 及其视图、图表、表单、抽屉 | React 主工作台 | 保留 |
| `frontend/src/lib/analysisViewIds.ts` | 视图注册、URL 恢复、类型来源 | 新增并保留 |
| `frontend/src/lib/jobState.ts` | 活跃/结果/失败状态判断 | 新增并保留 |
| `frontend/src/lib/workspaceErrors.ts` | API 异常与任务失败恢复文案 | 新增并保留 |
| `frontend/src/lib/paperMetadata.ts` | 作者、DOI、来源、完整度、展示标题 | 拆分后保留 |
| `frontend/src/lib/paperCollection.ts` | 论文搜索、筛选、排序、作者/期刊排行 | 拆分后保留 |

### Legacy 保留

| 模块 | 当前用途 | 不删除原因 |
|---|---|---|
| `code/app.py` | Streamlit legacy 入口 | 仍可启动，`test_app_helpers.py` 持续覆盖 |
| `src/visualization/charts.py` | Streamlit 图表适配 | 被 legacy `app.py` 实际调用 |
| `src/visualization/app_helpers.py` | Streamlit 分析装配 | 被 legacy `app.py` 实际调用 |
| `pandas`、`plotly`、`streamlit` 依赖 | Streamlit legacy | 主 React 路径不依赖，但删除会破坏 legacy 入口 |

建议后续通过明确的下线批次移除 Streamlit 入口、对应依赖和测试，而不是在 Batch 23 直接删除。

### 仅测试/验收使用

| 模块 | 用途 | 是否进入生产包 |
|---|---|---|
| `tests/fixtures/*` | 离线 demo 与测试固定数据 | 被 demo 读取，不进入 React 包 |
| `scripts/batch23_acceptance_server.py` | 注入确定假 fetcher 的本地验收服务 | 否 |
| `frontend/scripts/batch23-acceptance.mjs` | Playwright Core + 本机 Edge 验收 | 否 |
| `frontend/tests/ui-contracts.test.mjs` | SSR/纯函数契约测试 | 否 |

### 已安全删除

| 删除项 | 原因 | 替代/兼容处理 |
|---|---|---|
| `frontend/src/lib/paper.ts` | 拆分后成为无引用的聚合层 | 调用方改为 `paperMetadata.ts` / `paperCollection.ts` |
| `KEYWORD_CATEGORY_LABELS` | 与 `TREND_CATEGORY_LABELS` 重复且无引用 | 保留 `lib/analysis.ts` 单一标签源 |
| `formatDateTime()` | 生产、测试均无引用 | 保留仍在使用的短日期、完整日期和相对时间函数 |
| `api/client.ts` 的公开 `reportUrl` 导出 | 仅客户端内部使用 | 改为模块内部函数 |
| `SearchRequest.public_payload()` | 无调用；敏感字段原本也未持久化 | 使用显式任务字段构造记录 |
| `ResponseCache.delete()` | 无调用；适配器使用 `delete_if_payload()` | 保留原子条件删除 |
| `QualityReport` / `SourceQualityReport` 的模拟属性 | `to_dict()` 和消费者直接使用 `*_count` 字段 | 保留稳定 JSON 契约 |

## 结构与重复逻辑处理

### 视图注册

原先六类视图同时存在于：

1. `types/api.ts` 的联合类型；
2. `lib/urlState.ts` 的 URL 白名单；
3. `lib/viewRegistry.tsx` 的展示注册表。

现在 `lib/analysisViewIds.ts` 是唯一 ID 顺序与类型来源。视图元数据仍集中在 `viewRegistry.tsx`，URL 解析复用同一守卫函数。

### 任务状态

`useWorkspace.ts`、`WorkspacePage.tsx` 和 `ResultsHeader.tsx` 原先各自手写活跃状态、结果状态或失败来源判断。现在统一由 `lib/jobState.ts` 提供：

- `isActiveJobStatus`
- `isResultJobStatus`
- `isTerminalFailureStatus`
- `hasFailedSource`

这避免分页、轮询和重试按钮对同一状态作出不同解释。

### 论文元数据与集合逻辑

原 `lib/paper.ts` 同时承担作者格式化、DOI、来源标签、完整度、搜索、筛选、排序和排行。现拆为：

- `paperMetadata.ts`：单项论文的展示和完整度；
- `paperCollection.ts`：集合搜索、排序和排行。

拆分后原文件无兼容调用，直接删除；不存在双重导出层。

### 网络布局

`networkLayout.ts` 从 515 行降至约 170 行，拆为：

- `networkGeometry.ts`：尺寸、初始位置、节点权重、边标准化和确定性随机源；
- `networkLabelLayout.ts`：标签候选、避让、宽度估算和截断；
- `networkLayout.ts`：d3-force simulation 编排。

固定 tick、稳定排序和标签避让算法没有改变，既有确定性/移动端零重叠测试继续通过。

### 来源错误契约

任务轮询的 `SourceProgressState` 已包含 `error_code`，但结果 JSON 的 `sources` 曾丢失该字段。Batch 23 将 `error_code` 加入 `SourceFetchResult`、重试快照、结果序列化和前端 `ResultSource`，避免 API 两条路径对失败来源给出不同结构。

## 长文件复审

前端生产文件当前最大约 402 行，六类 TSX 视图均低于 300 行。网络布局拆分后最大文件为约 265 行。

仍超过 400 行的 Python 文件保留原因：

| 文件 | 行数级别 | 保留原因 |
|---|---|---|
| `src/analysis/topic_suggestion.py` | 766 | 单一评分算法、输入规整与解释生成，边界测试密集 |
| `web/jobs.py` | 677 | 锁、线程池、持久化、取消、超时和恢复属于同一事务边界 |
| `src/visualization/charts.py` | 649 | legacy Plotly 适配，等待 Streamlit 下线时整体移除 |
| `src/apis/aggregator.py` | 648 | 多源并发、质量报告与引用诊断共享状态契约 |
| `src/utils/export.py` | 612 | Markdown/CSV 报告列定义与格式约定集中 |
| `src/processing/deduplicate.py` | 605 | 去重规则、冲突保护和可追溯合并高度耦合 |

这些文件没有在 Batch 23 做跨模块大重构。只有出现新功能继续显著扩张时才建议拆分，并先建立模块级契约测试。

## 建议后续保留

1. 保留 `web/jobs.py` 的公共导入兼容面，直到外部脚本迁移完成。
2. 保留 Streamlit legacy 一个明确发布周期，再整体移除依赖与测试。
3. Semantic Scholar 不再作为活动来源；仅保留历史结果展示和重试过滤，不恢复请求字段、环境变量或执行器。
4. 真实外部 API 的限流、断网和字段漂移仍需在非受限网络复验；本轮假 fetcher 通过不等于真实联网通过。

## 浏览器审计入口

验收报告：

`C:\Users\JJ\.codex\visualizations\2026\12\12\01a2691f-4e61-7881-aafc-2484fd0be035\batch23\acceptance-report.json`

PNG 目录：

`C:\Users\JJ\.codex\visualizations\2026\12\12\01a2691f-4e61-7881-aafc-2484fd0be035\batch23\`

共执行 42 项检查，其中 32 项为三视口页面级 DOM 扫描；35 次截图断言落到 33 个唯一 PNG 文件，全部非空。
