# 文脉 Research Atlas：代码、运行与契约

本文只说明代码目录、运行入口、API、数据契约、模块边界、测试和限制。当前阶段与验证数字见 [项目当前状态](../doc/PROJECT_STATUS.md)，产品验收见 [最终验收记录](../doc/FINAL_ACCEPTANCE.md)，视觉与交互规范见 [设计系统](../DESIGN.md)。

## 1. 正式入口

主界面是 React + TypeScript，主后端是 FastAPI。正式运行只使用一个端口：

```text
http://127.0.0.1:8000
```

FastAPI 同时提供 `/api`、React 构建产物、SPA 深链和静态资源。`5173` 只用于显式 Vite 开发，`8043` 只用于注入假 fetcher 的隔离验收，二者都不是正式入口。

```powershell
cd "code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

`start.ps1` 的行为：

- 比较前端源码、配置和锁文件与 `web/static/dist/index.html` 的修改时间。
- 构建缺失或过期时执行 `npm run build`。
- 检查已占用端口的 `/api/health`，只复用严格匹配的 `production` 服务。
- 拒绝 `runtime=acceptance`、缺少 `runtime` 或版本不一致的服务。
- 必要时在隐藏进程中启动 Uvicorn，日志写入 `code/.runtime/`。
- 固定绑定 `127.0.0.1:8000`，不提供 `-Lan`、二维码或手机部署入口。

只启动后端：

```powershell
cd "code"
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
|-- start.ps1                 正式单端口启动
|-- start-backend.ps1         仅后端启动
|-- app.py                    Streamlit legacy
|-- requirements.txt          Python 运行与测试依赖
|-- src/
|   |-- apis/                 三源 Adapter、聚合、deadline
|   |-- models/               统一实体
|   |-- processing/           归一化、质量门、去重、作者/期刊对齐
|   |-- analysis/             关键词、趋势、图、方向与选题
|   |-- visualization/        Streamlit legacy 图表
|   `-- utils/                缓存、导出和通用错误
|-- web/
|   |-- app.py                FastAPI 路由与静态服务
|   |-- schemas.py            请求/响应 Pydantic schema
|   |-- serializers.py        公开 JSON、旧结果升级和窗口边界
|   |-- job_models.py         任务模型和状态
|   |-- job_store.py          原子持久化
|   |-- job_runner.py         在线/离线执行与重试合并
|   |-- jobs.py               调度、取消、超时、恢复兼容入口
|   `-- static/dist/          构建产物目录，仅跟踪 .gitkeep
|-- frontend/
|   |-- src/                  React 工作台
|   |-- tests/                前端契约测试
|   `-- scripts/              浏览器验收与真实检索脚本
`-- tests/                    后端、数据、脚本和 API 回归
```

## 3. 模块边界

### 生产路径

| 模块 | 职责 |
|---|---|
| `src/apis/` | Crossref、OpenAlex、arXiv 请求、分页、限流、deadline、聚合和引用诊断 |
| `src/pipeline.py` | 从统一论文到去重、分析、方向、报告和逐组件错误隔离 |
| `src/processing/` | 归一化、质量门、保守去重、作者/期刊对齐 |
| `src/analysis/` | 关键词、趋势、共现图、引用图、选题和方向推荐 |
| `web/job_models.py`、`job_store.py`、`job_runner.py`、`jobs.py` | 后台任务生命周期、并发控制和持久化 |
| `web/schemas.py`、`serializers.py`、`app.py` | 请求校验、公开 JSON、API 和单端口静态服务 |
| `frontend/src/` | React 检索、任务、六视图、导出、详情和响应式 Web 交互 |

活动来源只在 `src/models/__init__.py` 定义为 Crossref、OpenAlex、arXiv。Semantic Scholar 属于退役来源，只允许旧任务和旧结果只读兼容，不恢复适配器、请求字段、环境变量或重试入口。

### Legacy

| 模块 | 保留原因 |
|---|---|
| `app.py` | Streamlit legacy 入口，仍由测试覆盖 |
| `src/visualization/charts.py` | legacy 图表适配 |
| `src/visualization/app_helpers.py` | legacy 页面装配 |
| `streamlit`、`plotly`、`pandas` | legacy 入口依赖 |

legacy 路径不是主产品验收入口。整体下线时应同时移除入口、测试和专属依赖。

### 仅测试或验收

| 模块 | 用途 |
|---|---|
| `tests/fixtures/` | 离线 demo 和固定回归数据 |
| `scripts/batch23_acceptance_server.py` | 隔离假 fetcher 服务 |
| `frontend/scripts/batch23-acceptance.mjs` | 失败、重试、恢复和 CSV 浏览器契约 |
| `frontend/scripts/batch26-single-port-acceptance.mjs` | 正式 8000 六档视口、六视图、详情、待办和触控矩阵 |
| `frontend/scripts/a3-error-paths.mjs` | 8043 断网、429、全限流、空结果、超时、取消和静态 404 |
| `frontend/scripts/a2-todo-acceptance.mjs` | 方向待办 v2、筛选、撤销、失效和焦点验收 |
| `frontend/scripts/a4-acceptance.mjs` | BibTeX、GB/T 剪贴板、触底加载和下拉刷新验收 |
| `frontend/scripts/a8-source-health-acceptance.mjs` | 来源健康四状态语义与两档布局专项 |
| `frontend/tests/` | 纯函数、SSR、交互契约和验收辅助断言 |

`src/analysis/direction_recommendation.py`、`web/serializers.py`、`web/jobs.py`、`web/job_runner.py`、`frontend/src/hooks/useWorkspace.ts` 和 legacy `src/visualization/charts.py` 是高耦合状态机或兼容边界。新增行为显著扩张时再按契约拆分。

## 4. 统一数据模型

所有来源先映射到五类实体，模块不得另造同义字段。

### Paper

| 字段 | 类型 | 说明 |
|---|---|---|
| `paper_id` | string | 系统内稳定标识 |
| `doi` | string / null | 规范 DOI，小写保存 |
| `arxiv_id` | string / null | 从真实标识提取的 versionless ID；旧记录可为 null |
| `title` | string | 题名 |
| `year` | integer / null | 无法可靠解析时为 null，不写 0 |
| `venue` | string / null | 期刊或会议 |
| `authors` | string list | 只保存真实作者字段 |
| `keywords` | string list | 可为空 |
| `abstract` | string / null | 摘要 |
| `citation_count` | integer | 非负被引数 |
| `source` | string list | 实际来源 |
| `raw` | object | 代表性原始响应，不进入前端公开结果 |
| `merged_paper_ids` | string list | 去重后的来源记录追踪 |
| `source_records` | object list | 跨源补全作者等字段所需记录 |
| `metadata_completeness` | object | 作者、摘要、DOI、期刊、年份、关键词完整性 |
| `quality_flags` | string list | 质量门保留原因或低质量标记 |

`authors_available` 由作者列表派生，不伪造占位作者。

### Author

| 字段 | 说明 |
|---|---|
| `author_id` | 系统内作者标识 |
| `name` | 展示姓名 |
| `aliases` | 当前保留空列表，尚未做跨源别名归并 |
| `affiliation` | 机构或 null |
| `paper_ids` | 关联论文 |
| `source` | 来源 API |
| `suspected_author_ids` | 同名或证据不足的疑似链接 |

### Venue

| 字段 | 说明 |
|---|---|
| `venue_id` | 系统内期刊/会议标识 |
| `name` | 名称 |
| `paper_ids` | 当前公开窗口内关联论文 |
| `paper_count` | 公开窗口内重算的论文数 |
| `average_citation_count` | 公开窗口内重算的平均被引 |
| `source` | 来源 API |

### Keyword

| 字段 | 说明 |
|---|---|
| `keyword_id` | 规范关键词 ID |
| `term` | 展示词项 |
| `paper_ids` | 出现该词的论文 |
| `frequency_by_year` | 年份到频次 |
| `growth_rate` | 可计算时提供近年增长率 |

### Citation

| 字段 | 说明 |
|---|---|
| `citation_id` | 匹配后生成稳定 ID，可为 null |
| `source_paper_id` | 引用方论文 ID，可为 null |
| `target_paper_id` | 被引方论文 ID，可为 null |
| `source` | 提供引用关系的来源 API |

## 5. 归一化、质量与去重

1. `normalize_paper(raw, source)` 保留来源和代表性原始返回；缺失字段返回空值，不伪造元数据。
2. DOI 清理后小写；年份只接受可靠整数；作者与关键词去空；原始记录用于追踪。
3. 默认质量门过滤封面、目录、编委会、前页、索引、ISBN 页和出版社说明；`include_low_quality=true` 才显式保留。
4. `placeholder_title` 是独立质量标记，只有题名疑似占位且缺少研究证据时才过滤。
5. 同一来源记录可从全部 `source_records` 补全真实作者，不用期刊名、出版社或来源名代替作者。
6. 去重先按 DOI 完全一致合并，再按规范化题名与年份合并；短题名或通用题名还要求作者证据。
7. 高相似题名需要至少一个规范作者交集；数字编号、分卷、冲突 DOI 或作者证据不足时进入疑似重复组，不强行合并。
8. 合并后保留来源、合并前 ID、来源记录、质量标记和可追溯计数。
9. `fetched_count`、`quality_retained_count`、`deduplicated_count` 在任务、结果、概览和 CSV 使用同一口径。
10. 作者只在姓名和机构均一致时合并；其余情况建立疑似关系，不强行归并。

## 6. 数据流

```text
Crossref / OpenAlex / arXiv
        |
        v
缓存与原始响应 -> 统一 Paper -> 质量门 -> 保守去重
                                      |
                    +-----------------+-----------------+
                    v                 v                 v
                作者/期刊对齐      关键词与趋势      引用映射与诊断
                    +-----------------+-----------------+
                                      v
                         图、核心论文、选题与方向推荐
                                      |
                                      v
                       公开 JSON / Markdown / CSV / React
```

- 原始 API 响应先缓存再解析；缓存不能保存凭据。
- 引用先映射到去重论文；无法匹配的端点按明确原因计数，不静默丢弃。
- 图、排行、代表论文、方向证据和报告只引用去重后的论文。
- 前端只消费 FastAPI 公开 JSON，不直接消费原始 API 响应。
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

- `topic` 去空白后不能为空。
- 年份必须是整数，且 `start_year <= end_year`。
- `sources` 只能包含三个活动来源。
- `limit_per_source` 为 1-1000。
- `timeout_seconds` 为 0.1-300 或 null。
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

## 8. 结果与公开窗口

关键顶层字段：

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
- venue `paper_count` 与平均被引从当前公开 `paper_ids` 重算。
- 结果 `sources` 非空时优先使用合并结果；空数组时回退任务来源。
- 失败来源重试只保存分析所需快照，不持久化完整 `raw` 和 `source_records`。
- 重试结果标明本次重试范围；未重试的成功来源沿用父任务快照。
- 旧结果恢复时先应用同一公开窗口，再重建来源、作者、期刊、关键词和方向边界。

`direction_recommendations` 提供 `emerging`、`bridging`、`foundational` 三类方向及证据、代表论文、相关论文和数据缺口。方向是当前样本上的启发式阅读线索，不是研究空白概率。

## 9. 引用导出数据契约

### BibTeX

- 选择状态与当前 `job_id` 绑定，job 不匹配时视为空集合。
- 文件名固定为 `wenmai-selected-<job_id>.bib`。
- citekey 由真实 DOI、arXiv ID 或作者/年份/题名生成前缀，再加稳定身份哈希。
- citekey 最终只保留 ASCII 字母、数字、`_`、`-`，并在批内去重。
- 只写真实存在的 `author`、`title`、`year`、`journal`/`howpublished`、`doi`、`eprint`、`archivePrefix`。
- 不写缺失的 volume、number、pages、publisher。
- 字段折叠控制字符，并转义反斜杠、花括号和 TeX 特殊字符，防止字段注入。

### GB/T 7714-2015

- `formatGBTCitation(paper)` 使用单篇顺序编码 `[1]`。
- 类型降级为 `J`、`C`、`EB/OL`、`J/OL`、`Z`。
- 作者超过三人保留前三人和“等”。
- 缺失卷期页、出版社或 venue 时省略，不生成推测值。
- 剪贴板先调用 `navigator.clipboard.writeText`，失败时使用 textarea 与 `document.execCommand("copy")`。

### 下拉刷新

- 只读取 `GET /api/jobs/{job_id}/result`，不重新请求 Crossref、OpenAlex 或 arXiv。
- 新载荷必须匹配当前 job 且包含 `papers`；否则显示失败提示并保留旧结果。
- 刷新中进行重复触发由 ref 锁阻止。

## 10. 并发、持久化与安全

- 任务执行器使用单进程线程池；多进程部署需要共享队列和跨进程存储锁。
- 任务结果通过 `job_store.py` 原子写入本地目录，并执行保留策略。
- 绝对 deadline 同时约束分页、重试、退避和请求前检查；过期来源标为 `timed_out`，已成功来源可形成部分结果。
- 单个来源超时只影响该来源；已进入操作系统的 HTTP 请求仍可能运行到自身 socket timeout。
- 公开 API 不返回 `raw`、`source_records`、环境值、邮箱或 API Key。
- `OPENALEX_MAILTO` 仅用于礼貌池；`/api/capabilities` 只返回是否配置。
- CSV 对公式起始字符做安全处理，防止电子表格解释为公式。
- 构建产物、`.env`、密钥、日志和临时文件不进入提交。

## 11. 测试与验收入口

完整门禁：

```powershell
cd "code"
python -m pytest
python -m compileall src web app.py
python -m pyflakes src web app.py
python -m vulture src web app.py --min-confidence 80

cd "frontend"
npm test
npm run typecheck
npm run build

cd "../.."
git diff --check
```

测试分层：

- `tests/test_*contracts.py`、`test_final_repair.py`、`test_start_scripts.py` 约束跨模块行为和运行入口。
- `tests/test_pipeline.py`、`test_deduplicate.py`、`test_graph.py`、`test_trends.py`、`test_topic_suggestion.py` 覆盖数据与算法。
- `tests/test_frontend_build.py` 约束前端构建契约和 TSX 文件规模。
- `tests/test_a9_document_contracts.py` 约束 10 份活动文档、归档标识、Git 安全规则和 Markdown 相对链接。
- `tests/test_a8_web_only_contracts.py`、`test_web_health_contracts.py` 约束 Web-only 启动、依赖、health、capabilities、SPA 和静态资源边界。
- `frontend/tests/` 覆盖视图、状态、恢复、CSV、可访问性、分页、方向、待办、引用导出和来源健康。

正式 8000 六档矩阵：

```powershell
cd "code/frontend"
$env:WENMAI_HEADLESS = "true"
$env:WENMAI_BATCH32_OUTPUT = "<本轮矩阵证据目录>"
npm run acceptance:a8
```

来源健康专项：

```powershell
$env:WENMAI_A8_OUTPUT = "<本轮来源健康证据目录>"
$env:WENMAI_A8_FILTERED_JOB_ID = "<三源成功且有质量过滤的复用任务号>"
$env:WENMAI_A8_PARTIAL_JOB_ID = "<部分失败复用任务号>"
$env:WENMAI_A8_EMPTY_JOB_ID = "<至少一个来源为 empty 的复用任务号>"
npm run acceptance:a8-source-health
```

窄窗口与引用专项：

```powershell
$env:WENMAI_A4_JOB_ID = "<至少 21 篇公开论文的既有结果任务号>"
npm run acceptance:a4
npm run acceptance:a2-todos
```

隔离异常路径只使用 8043 假 fetcher：

```powershell
cd "code"
python scripts/batch23_acceptance_server.py --port 8043
```

```powershell
cd "code/frontend"
$env:WENMAI_HEADLESS = "true"
$env:WENMAI_ACCEPTANCE_URL = "http://127.0.0.1:8043"
npm run acceptance:a3-errors
```

## 12. 已知限制

- 外部学术 API 受网络策略、限流、超时和字段漂移影响；结构化失败不等同于功能测试失败。
- 真实任务号只在本地数据保留期内可读取。
- `Author.aliases` 尚未做跨源别名归并；同名或证据不足时只建立疑似关系。
- 小样本引用图可能只有少量边；图边上限主要由契约夹具覆盖。
- 构建产物不提交；FastAPI 只有在前端构建后才服务生产 SPA。
- 方向待办只保存在当前浏览器 `localStorage`；损坏数据回退为空列表。
- 待办面板打开时会对每个唯一 job 读取一次结果接口判断可用性。
- BibTeX 选择只在当前论文视图和 job 内有效，不持久化。
- 下拉刷新只读取当前任务快照，不重新请求学术 API。
- Paper 当前没有卷、期、页码和出版社字段，GB/T 不补造这些字段。
- 剪贴板回退依赖 `execCommand("copy")`；禁用复制能力的嵌入环境会显示失败。
- 正式服务固定绑定 `127.0.0.1`，不提供局域网或公网访问。

当前测试数字、最终验证状态和未执行项以 [项目当前状态](../doc/PROJECT_STATUS.md) 与 [最终验收记录](../doc/FINAL_ACCEPTANCE.md) 为准。
