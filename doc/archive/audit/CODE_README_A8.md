# 文脉 Research Atlas：代码、运行与契约（A8 归档快照）

> 归档说明：本文件是 A9 合并前的代码说明全文，保留 A4/A7/A8 过程细节。当前运行、API、数据契约和模块边界以 `code/README.md` 为准。

本文只说明代码目录、稳定接口、数据流、模块边界、运行命令和已知限制。当前阶段、批次和易漂移验证数字以 [项目当前状态](../../PROJECT_STATUS.md) 为准，产品最终验收以 [最终验收记录](../../FINAL_ACCEPTANCE.md) 为准。

## 1. 系统入口

主界面是 React + TypeScript 工作台，主后端是 FastAPI。正式运行只使用一个端口：

```text
http://127.0.0.1:8000
```

FastAPI 同时提供 `/api`、React 构建产物、SPA 深链和静态资源。`5173` 只用于显式 Vite 热更新，`8043` 只用于注入假 fetcher 的隔离验收。

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

`start.ps1` 的行为：

- 比较前端源码、配置和锁文件与 `web/static/dist/index.html` 的修改时间；
- 构建缺失或过期时执行 `npm run build`；
- 检查已占用端口的 `/api/health`，只复用严格匹配当前版本的 `runtime=production` 服务；
- 必要时在隐藏进程中启动 Uvicorn，并把运行日志放入 `code/.runtime/`；
- 拒绝把 `runtime=acceptance`、缺少 `runtime` 或版本不一致的服务当作正式后端。
- Uvicorn 固定监听 `127.0.0.1:8000`；A8 已删除 `-Lan`、内网地址发现、二维码和手机部署入口。

只启动后端：

```powershell
cd code
.\start-backend.ps1
```

后端热重载：

```powershell
.\start-backend.ps1 -Reload
```

显式开发模式：

```powershell
.\start.ps1 -Dev -SkipInstall
```

## 2. 目录

```text
code/
├── start.ps1                 正式单端口启动
├── start-backend.ps1         仅后端启动
├── app.py                    Streamlit legacy
├── requirements.txt          Python 运行与测试依赖
├── src/
│   ├── apis/                 三源 Adapter、聚合、deadline
│   ├── models/               统一实体
│   ├── processing/           归一化、质量门、去重、作者/期刊对齐
│   ├── analysis/             关键词、趋势、图、方向与选题
│   ├── visualization/        Streamlit legacy 图表
│   └── utils/                缓存、导出和通用错误
├── web/
│   ├── app.py                FastAPI 路由和静态资源
│   ├── schemas.py            请求/响应 Pydantic schema
│   ├── serializers.py        公开 JSON、旧结果升级和窗口边界
│   ├── job_models.py         任务模型和状态
│   ├── job_store.py          原子持久化
│   ├── job_runner.py         在线/离线执行与重试合并
│   ├── jobs.py               调度、取消、超时、恢复兼容入口
│   └── static/dist/          构建产物目录，仅跟踪 .gitkeep
├── frontend/
│   ├── src/                  React 工作台
│   ├── tests/                前端契约测试
│   └── scripts/              浏览器验收与真实检索脚本
└── tests/                    后端、数据、脚本和 API 回归
```

## 3. 模块分类与维护边界

### 生产路径

| 模块 | 职责 |
|---|---|
| `src/apis/` | Crossref、OpenAlex、arXiv 请求、分页、限流、deadline、聚合和引用诊断 |
| `src/pipeline.py` | 从统一论文到去重、分析、方向、报告和逐组件错误隔离 |
| `src/processing/` | 归一化、质量门、保守去重、作者/期刊对齐 |
| `src/analysis/` | 关键词、趋势、共现图、引用图、选题和方向推荐 |
| `web/job_models.py`、`job_store.py`、`job_runner.py`、`jobs.py` | FastAPI 后台任务生命周期 |
| `web/schemas.py`、`serializers.py`、`app.py` | 请求校验、公开 JSON、API 和单端口静态服务 |
| `frontend/src/` | React 检索、任务、六视图、导出、详情和窄窗口响应式 Web 交互 |

活动来源只在 `src/models/__init__.py` 定义为 Crossref、OpenAlex、arXiv。Semantic Scholar 属于退役来源，只允许旧任务和旧结果的只读兼容，不恢复 Adapter、请求字段或环境变量。

### Legacy 路径

| 模块 | 保留原因 |
|---|---|
| `app.py` | Streamlit legacy 入口，仍由测试覆盖 |
| `src/visualization/charts.py` | legacy 图表适配 |
| `src/visualization/app_helpers.py` | legacy 页面装配 |
| `streamlit`、`plotly`、`pandas` | legacy 入口依赖 |

legacy 路径不是主产品验收入口。整体下线时应同时移除入口、测试和专属依赖，不做零散删除。

### 仅测试或验收使用

| 模块 | 用途 |
|---|---|
| `tests/fixtures/` | 离线 demo 和固定回归数据 |
| `scripts/batch23_acceptance_server.py` | 隔离假 fetcher 服务 |
| `frontend/scripts/batch23-acceptance.mjs` | 失败、重试、恢复和 CSV 浏览器契约 |
| `frontend/scripts/batch26-single-port-acceptance.mjs` | 正式 8000 六视图、六视口、高级设置、论文详情、待办和触控矩阵 |
| `frontend/scripts/batch25-live-search.mjs` | 真实三源浏览器证据 |
| `frontend/scripts/a3-error-paths.mjs` | 8043 断网、429、全限流、空结果、超时、取消和静态 404 |
| `frontend/scripts/a3-live-success.mjs` | 已存在真实 completed 任务的完整成功、分页、待办和分享复核 |
| `frontend/scripts/a2-todo-acceptance.mjs` | 正式 8000 方向待办 schema v2、状态、筛选、撤销、失效、移动和焦点验收 |
| `frontend/scripts/a4-acceptance.mjs` | BibTeX、GB/T 剪贴板、移动 observer、下拉刷新失败保留和降级验收 |
| `frontend/scripts/acceptanceChecks.mjs` | 原始触控尺寸、裁切、重叠和 Tab 顺序验收 helper |
| `frontend/tests/ui-contracts.test.mjs` | 纯函数、SSR 和交互契约 |

### 保留的大文件边界

`src/analysis/direction_recommendation.py`、`web/serializers.py`、`web/jobs.py`、`web/job_runner.py`、`frontend/src/hooks/useWorkspace.ts` 和 legacy `src/visualization/charts.py` 均有高耦合状态机或兼容边界。只有在新增行为显著扩张时，才先补契约测试再拆分。

## 4. 统一数据模型

所有来源先映射到五类实体，模块不得自行另造同义字段。

### Paper

| 字段 | 类型 | 说明 |
|---|---|---|
| `paper_id` | string | 系统内稳定标识 |
| `doi` | string / null | 规范 DOI，小写保存 |
| `arxiv_id` | string / null | 从真实 arXiv 标识提取的 versionless ID；旧记录缺失时为 null |
| `title` | string | 题名 |
| `year` | integer / null | 无法可靠解析时为 null，不写 0 |
| `venue` | string / null | 期刊或会议 |
| `authors` | string list | 只保存真实作者字段 |
| `keywords` | string list | 可为空 |
| `abstract` | string / null | 摘要 |
| `citation_count` | integer | 非负被引数 |
| `source` | string list | 实际来源 |
| `raw` | object | 代表性原始响应 |
| `merged_paper_ids` | string list | 去重后的来源记录追踪 |
| `source_records` | object list | 作者等字段跨源补全所需记录 |
| `metadata_completeness` | object | 作者、摘要、DOI、期刊、年份、关键词完整性 |
| `quality_flags` | string list | 质量门保留原因或低质量标记 |

`authors_available` 由作者列表派生，不伪造占位作者。

### Author

| 字段 | 类型 | 说明 |
|---|---|---|
| `author_id` | string | 系统内作者标识 |
| `name` | string | 展示姓名 |
| `aliases` | string list | 当前保留空列表，尚未做跨源别名归并 |
| `affiliation` | string / null | 机构 |
| `paper_ids` | string list | 关联论文 |
| `source` | string list | 来源 API |
| `suspected_author_ids` | string list | 同名或证据不足的疑似链接 |

### Venue

| 字段 | 类型 | 说明 |
|---|---|---|
| `venue_id` | string | 系统内期刊/会议标识 |
| `name` | string | 名称 |
| `paper_ids` | string list | 关联论文 |
| `paper_count` | integer | 公开窗口内重算的论文数 |
| `average_citation_count` | float | 公开窗口内重算的平均被引 |
| `source` | string list | 来源 API |

### Keyword

| 字段 | 类型 | 说明 |
|---|---|---|
| `keyword_id` | string | 规范关键词 ID |
| `term` | string | 展示词项 |
| `paper_ids` | string list | 出现该词的论文 |
| `frequency_by_year` | integer map | 年份到频次 |
| `growth_rate` | float / null | 可计算时提供近年增长率 |

### Citation

| 字段 | 类型 | 说明 |
|---|---|---|
| `citation_id` | string / null | 匹配后生成稳定 ID |
| `source_paper_id` | string / null | 被引论文 ID |
| `target_paper_id` | string / null | 引用论文 ID |
| `source` | string | 提供引用关系的来源 API |

## 5. 归一化、质量与去重契约

1. `normalize_paper(raw, source)` 保留来源和代表性原始返回；输入字段缺失时返回空值，不伪造元数据。
2. DOI 先清理再小写；年份只接受可靠整数；作者与关键词去空；原始记录用于追踪而不直接暴露给前端。
3. 默认质量门过滤封面、目录、编委会、前页、索引、ISBN 页和出版社说明；`include_low_quality=true` 才能显式保留。
4. 同一来源记录可从全部 `source_records` 补全真实作者，不用期刊名、出版社或来源名代替作者。
5. 去重先按 DOI 完全一致合并，再按规范化题名与年份合并。短题名或通用题名还要求作者证据。
6. 高相似题名需要至少一个规范作者交集；数字编号、分卷、冲突 DOI 或作者证据不足时进入疑似重复组，不强行合并。
7. 合并后必须保留来源、合并前 ID、来源记录、质量标记和可追溯计数。
8. `fetched_count`、`quality_retained_count`、`deduplicated_count` 在任务、结果、概览和 CSV 中使用同一口径。

## 6. 数据流

```text
Crossref / OpenAlex / arXiv
        │
        ▼
缓存与原始响应 → 统一 Paper → 质量门 → 保守去重
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
                作者/期刊对齐      关键词与趋势      引用映射与诊断
                    └─────────────────┼─────────────────┘
                                      ▼
                         图、核心论文、选题与方向推荐
                                      │
                                      ▼
                       公开 JSON / Markdown / CSV / React 工作台
```

- 原始 API 响应必须先缓存再解析；缓存不能保存凭据。
- 引用先映射到去重后的论文；无法匹配的端点按明确原因计数，不静默丢弃。
- 图、排行、代表论文、方向证据和报告只引用去重后的论文。
- 前端只消费 FastAPI 的公开 JSON，不直接消费原始 API 响应。
- `web` 模块导入不修改任务；ASGI lifespan 负责启动恢复、孤儿结果清理和保留策略。

## 7. Web API

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/health` | 服务、版本和 `production/acceptance` 身份 |
| `GET` | `/api/capabilities` | OpenAlex mailto 布尔状态、实际注册来源和三源能力布尔 |
| `POST` | `/api/search` | 创建后台检索，返回 202 |
| `POST` | `/api/demo` | 创建本地 fixture 任务 |
| `GET` | `/api/jobs/{job_id}` | 任务、逐源进度、耗时和错误 |
| `POST` | `/api/jobs/{job_id}/cancel` | 取消等待中的任务 |
| `POST` | `/api/jobs/{job_id}/retry-failed` | 只重试活动来源中的失败项 |
| `GET` | `/api/jobs/{job_id}/result` | 读取完成或部分失败结果 |
| `GET` | `/api/jobs/{job_id}/report?format=md\|csv` | 下载报告 |

检索请求：

```json
{
  "topic": "software testing",
  "start_year": 2021,
  "end_year": 2026,
  "sources": ["crossref", "openalex", "arxiv"],
  "limit_per_source": 20,
  "timeout_seconds": 30,
  "force_refresh": false,
  "include_low_quality": false
}
```

约束：

- `topic` 去空白后不能为空；
- 年份必须是整数，且 `start_year <= end_year`；
- `sources` 只能包含三个活动来源；
- `limit_per_source` 为 1-1000；
- `timeout_seconds` 为 0.1-300 或 null；
- schema 禁止未知字段。

任务状态：

```text
queued / running / completed / partial / failed / cancelled / timed_out
```

来源状态：

```text
queued / running / success / empty / failed / cancelled / timed_out
```

常见结构化错误包括 `validation_error`、`not_found`、`result_unavailable`、`report_unavailable`、`rate_limited`、`network_restricted`、`api_timeout`、`deadline_exceeded`、`retry_unavailable` 和 `retry_conflict`。公开响应不返回原始堆栈、邮箱或密钥。

## 8. 结果契约

结果 JSON 的关键顶层字段：

```text
job_id / status / is_demo / query / summary / sources
papers / citations / authors / venues / keywords
trend / graphs / limits / totals / suggestions
direction_recommendations / diagnostics / quality_report / generated_at
```

- `graphs` 只保留 canonical `graphs.keywords` 与 `graphs.citations`。
- `limits` 和 `totals` 同时存在；受控列表不能伪装成完整总量。
- 默认公开窗口为论文 500、关键词 200、引用 1000、作者 500、期刊 200、引用/关键词图边 1000。
- 关键词图默认最多 200 节点；引用图默认最多 500 节点。
- 公开窗口会重新约束 authors、venues、keywords、citations、graphs 和方向代表论文。
- venue `paper_count` 与平均被引在公开窗口内重算。
- `direction_recommendations` 提供 `emerging`、`bridging`、`foundational` 三类方向及证据、代表论文、相关论文和数据缺口。
- 旧结果恢复时先应用同一公开窗口，再从任务来源回退空 `result.sources`。
- 失败来源重试只保存分析所需快照，不持久化完整 `raw` 和 `source_records`。

## 9. A4 导出、引用与响应式触控契约

### BibTeX

- 论文视图维护当前 job 的显式选择，支持单篇、当前已加载“本页可见”和清空；job 不匹配时选择集合视为空。
- 空选择禁用导出并关联中文说明；下载文件名固定为 `wenmai-selected-<job_id>.bib`。
- citekey 由真实 DOI、arXiv ID 或作者/年份/题名生成可读前缀，再附加 8 位身份哈希；最终只保留 ASCII 字母、数字、`_`、`-` 并在批内去重。
- `@article`/`@misc` 只写真实存在的 `author`、`title`、`year`、`journal`/`howpublished`、`doi`、`eprint`、`archivePrefix`；不写卷期页和出版社。
- 字段折叠换行和制表符，并转义反斜杠、花括号、`% & # _ $ ^ ~`，防止闭合字段或注入第二 entry。

### GB/T 7714-2015

- 详情“复制引用”调用 `formatGBTCitation(paper)`，单篇固定 `[1]`，并显示“不影响正文编号”。
- 类型降级为 `J`、`C`、`EB/OL`、`J/OL`、`Z`；作者超过三人保留前三人和“等”；不生成缺失的卷期页、出版社。
- `clipboard.ts` 先尝试 `navigator.clipboard.writeText`，失败或无 API 时使用隐藏 textarea 与 `document.execCommand("copy")`；两者都失败才显示错误。
- 成功使用 `role=status`，失败使用 `role=alert`，均提供中文和 `aria-live`。

### 窄窗口与触摸

- `useVisibleItems(..., { autoLoadOnMobile: true })` 在宽度不超过 767px 且 `IntersectionObserver` 存在时观察分页 sentinel 并追加下一页。
- observer 不可用、桌面或非论文列表继续显示原“加载更多”；页大小仍为 20/50/100。
- `PullToRefresh` 只在触摸设备、`window.scrollY <= 1`、单指纵向下拉时启动；64px 阈值后松手请求当前结果。
- 下拉视觉状态和 ARIA live 覆盖下拉、松开、刷新中、成功和失败；刷新进行中由 ref 锁阻止重复请求。
- `WorkspaceController.refreshResult` 不进入 blocking skeleton，也不先清空 result；响应必须匹配当前 job 且包含 papers，否则抛给本地失败提示并保留旧数据。
- 刷新只读取 `GET /api/jobs/{job_id}/result`，不触发上游学术 API 重检。

### A8 Web-only 与来源健康

- 正式服务只绑定 `127.0.0.1:8000`；生产源码、依赖和前端入口中不存在 `-Lan`、二维码、`qrcode` 或 `/mobile` 页面。
- `/api/health`、`/api/capabilities` 和通用 SPA 深链继续由 FastAPI 单端口提供；`source_capabilities` 只返回三个活动来源的布尔能力，不泄露环境值。
- `lib/sourceHealth.ts` 是来源状态颜色、图例、计数文案、错误层级和图表行数据的单一视图模型；列表、图表 tooltip、图表读数表与概览来源统计共同消费。
- 状态固定为成功、空结果、失败和质量过滤；质量过滤使用蓝色，空结果使用琥珀色，二者不得共用无法区分的色值。
- 来源摘要明确写为 `抓取 N · 保留 N · 过滤 N · 去重贡献 N`；图表使用单行“质量保留 + 质量过滤”堆叠条，不使用易误读的双柱或双数字坐标。
- 结果和运行中标题使用 `app-focus-heading` 的 sticky 头栏滚动净空；1440、1280、1160、1024、935 和 390 六档验证标题遮挡为 0。
- `390×844` 仍作为响应式 Web 窄窗口回归，不再作为手机部署或独立移动端产品承诺。

### A7 总验收边界

- A7 不改变产品、API 版本、活动来源或数据契约，只补齐总验收发现和验收覆盖。
- `390x844` 移动顶部“打开方向待办”按钮必须有至少 40px 宽度；对应失败优先契约是 `mobile direction todo entry reserves a 40px touch target`。
- 方向证据摘要不得使用 `line-clamp` 隐藏正文；A7 加强扫描已移除该裁切并加入 SSR 契约。
- 验收器用原始 DOM 尺寸而非四舍五入结果执行 40px 判断；裁切、文本/控件重叠和连续 Tab 序列均由 `acceptanceChecks.mjs` 与浏览器脚本共同断言。
- `ApiTimeoutError` 映射为来源 `timed_out` / `api_timeout`；OpenAlex transport 错误先脱敏联系信息再保留受限网络标记；全源失败只有错误类别一致时才使用顶层 network/rate-limit 文案。
- 正式 8000 的六档 × 六视图矩阵使用 `acceptance:a8`；来源健康三状态组合使用 `acceptance:a8-source-health`；A4 专项仍使用至少 21 篇公开论文的真实任务。
- `force_refresh=false` 的毫秒级多源任务只能作为缓存参考；真实检索结论必须检查 `force_refresh`、逐源状态和耗时。部分失败可如实保留，失败来源按门禁只重试一次。
- 正式回归还要求 5173/8043 关闭、仅 `127.0.0.1:8000` 监听、health 为 `wenmai-api / production / batch-32`。

## 10. 测试与验收

完整命令：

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

A8 最终回归在 2026-12-14 的现场结果：

| 命令 | 结果 |
|---|---|
| `python -m pytest` | 592 passed，1 个既有 Starlette/httpx 警告 |
| `npm test` | 102 passed |
| `npm run typecheck` | exit 0 |
| `npm run build` | exit 0，2929 modules，构建后无额外跟踪改动 |
| `python -m compileall src web app.py` | exit 0 |
| `python -m pyflakes src web app.py` | exit 0 |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出 |
| `git diff --check` | exit 0，仅文本 LF/CRLF 提示 |

测试分层：

- `tests/test_*contracts.py`、`test_final_repair.py` 和 `test_start_scripts.py` 约束跨模块行为与运行入口；
- `tests/test_pipeline.py`、`test_deduplicate.py`、`test_graph.py`、`test_trends.py`、`test_topic_suggestion.py` 覆盖数据和处理算法；
- `tests/test_frontend_build.py` 约束前端构建契约和 TSX 文件规模；
- `tests/test_a8_web_only_contracts.py`、`tests/test_web_health_contracts.py` 约束 Web-only 启动、依赖、通用 SPA/health 契约和移动入口下线；
- `frontend/tests/ui-contracts.test.mjs` 覆盖既有视图、状态、恢复、CSV、可访问性、分页、方向相关度和待办；
- `frontend/tests/a4-contracts.test.mjs` 覆盖选择/job 隔离、citekey、DOI/arXiv 字段、缺失字段、转义、GB/T 降级、剪贴板成功与失败、observer 模式和下拉阈值；
- `frontend/tests/a8-contracts.test.mjs` 覆盖来源健康单一视图模型、四状态区分、明确计数、概览同口径和 sticky 标题净空；
- fake fetcher 验收必须使用隔离端口和 `runtime=acceptance`。

浏览器验收：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
$env:WENMAI_BATCH32_OUTPUT='<本轮六档 Web 矩阵证据目录>'
npm run acceptance:a8
```

`acceptance:a8` 使用正式 8000，检查 `/mobile` 不再渲染自检页、顶部控件名称、sticky 标题净空、六档视口 × 六视图、高级设置、论文详情、方向待办和 Tab 焦点。

来源健康专项：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
$env:WENMAI_A8_OUTPUT='<本轮来源健康证据目录>'
$env:WENMAI_A8_FILTERED_JOB_ID='<三源成功且有质量过滤的复用任务号>'
$env:WENMAI_A8_PARTIAL_JOB_ID='<部分失败复用任务号>'
npm run acceptance:a8-source-health
```

`acceptance:a8-source-health` 创建离线 demo 验证全成功，并对两份复用任务分别验证部分失败和质量过滤明显状态；每份在 1440×900、935×900 下检查四色图例、明确计数、tooltip、行内重叠、页面横向溢出和概览同口径。

异常路径使用隔离 8043：

```powershell
cd code
python scripts/batch23_acceptance_server.py --port 8043
```

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
$env:WENMAI_ACCEPTANCE_URL='http://127.0.0.1:8043'
npm run acceptance:a3-errors
```

`acceptance:a3-errors` 覆盖 `network_restricted`、单源 429、全源限流、空结果、超时、取消和静态资源 404。假 fetcher 只监听隔离端口，不作为正式入口。

已存在真实 `completed` 任务的复验：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
$env:WENMAI_A3_LIVE_JOB_ID='<32 位任务号>'
npm run acceptance:a3-live-success
```

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
npm run acceptance:a2-todos
```

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
$env:WENMAI_A4_JOB_ID='<至少 21 篇公开论文的既有结果任务号>'
npm run acceptance:a4
```

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
npm run acceptance:live-search
```

当前证据、任务号、六视口矩阵和边界见 [最终验收记录](../../FINAL_ACCEPTANCE.md)。

## 11. 已知限制

- 外部学术 API 受网络策略、限流、超时和字段漂移影响；结构化失败不等同于功能测试失败。
- 单个来源触发绝对 deadline 时只把该来源标为 `timed_out`；已进入操作系统的 HTTP 请求仍可能运行到自身超时。
- 任务执行器是单进程线程池，多进程部署需要共享队列和跨进程存储锁。
- `Author.aliases` 尚未做跨来源别名归并；同名或证据不足时只建立疑似关系。
- 真实小样本的引用图可能只有少量边；加载更多和图边上限主要由契约夹具覆盖。
- 构建产物不提交；FastAPI 只有在 `npm run build` 后才服务生产 SPA。
- 方向待办只保存在当前浏览器 `localStorage` 的 schema v2 信封中；v1 会自动迁移，损坏数据回退为空列表且不写服务端。
- 待办面板打开时会对每个唯一 job 读取一次结果接口来判定失效；跨大量历史任务时应评估更轻量的服务端可用性接口。
- BibTeX 选择只在当前论文视图和当前 job 内有效，不写入 localStorage；离开视图后需要重新选择。
- 下拉刷新只读取当前任务已保存的公开结果，不重新请求活动学术来源；需要更新上游数据时应新建检索或重试失败来源。
- 统一 Paper 当前没有卷、期、页码和出版社字段，GB/T 7714 不生成这些缺失项；会议类型根据 venue 文本和 arXiv 标识降级判断。
- 剪贴板回退依赖浏览器 `execCommand("copy")`；现代浏览器和权限失败路径已覆盖，但完全禁用复制能力的嵌入环境仍会显示失败状态。
- 正式服务固定绑定 `127.0.0.1`，不提供局域网或公网访问；需要跨设备演示时应在本机浏览器完成，或另立经过安全评审的部署需求。
- 历史计划和长批次过程只用于追溯，不能作为当前任务或状态源。对应归档入口见 [文档索引](../../DOC_INDEX.md)。
