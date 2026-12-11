# 多源学术 API 文献趋势分析与选题辅助平台

## 当前状态

Batch 1-15 已完成。当前系统支持：

1. Crossref、OpenAlex、Semantic Scholar 和 arXiv 四源检索；
2. 统一论文模型、保守去重和来源追溯；
3. 年度趋势、关键词抽取、关键词共现和论文引用网络；
4. 基于明示指标的可解释选题线索；
5. 不依赖 Streamlit 的 FastAPI JSON API、后台任务、逐源进度、取消与超时；
6. 任务结果和报告落盘，服务重启后可按 `job_id` 恢复；
7. 本地 fixture 的离线 demo，以及 Markdown/CSV 报告下载；
8. 为 React SPA 预留的静态目录和 fallback。

Batch 15 的 Web API 不导入 Streamlit。`app.py` 是 Batch 11-14 的旧工作台，
React 主界面将在 Batch 16 接入。

## 环境与运行

要求 Python 3.11+。

```powershell
cd code
python -m pip install -r requirements.txt
python -m uvicorn web.app:app --host 127.0.0.1 --port 8000
```

健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

接口文档由 FastAPI 自动提供：

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/openapi.json`

旧 Streamlit 工作台仍可在迁移期间单独运行：

```powershell
streamlit run app.py
```

默认地址为 `http://localhost:8501`。

## Web API

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/health` | 服务健康状态 |
| `POST` | `/api/search` | 创建后台检索任务，返回 `202` 和 `job_id` |
| `GET` | `/api/jobs/{job_id}` | 轮询任务、逐源进度、耗时、状态和错误 |
| `POST` | `/api/jobs/{job_id}/cancel` | 取消等待中的任务；终态任务幂等返回 |
| `GET` | `/api/jobs/{job_id}/result` | 获取完成或部分失败任务的结构化结果 |
| `POST` | `/api/demo` | 创建本地 fixture 离线演示任务 |
| `GET` | `/api/jobs/{job_id}/report?format=md\|csv` | 下载报告 |

检索请求示例：

```json
{
  "topic": "microservice reliability",
  "start_year": 2020,
  "end_year": 2026,
  "sources": ["crossref", "openalex", "semantic_scholar", "arxiv"],
  "limit_per_source": 20,
  "timeout_seconds": 30,
  "force_refresh": false
}
```

可选参数 `semantic_scholar_api_key` 或短名 `s2_api_key` 只用于当前任务。
Key 不会进入任务 JSON、结果、报告或错误响应，也不会被记录到日志。
未在请求中提供时，Semantic Scholar Adapter 只从 `S2_API_KEY` 环境变量读取。

任务状态为 `queued`、`running`、`completed`、`partial`、`failed`、
`cancelled` 或 `timed_out`。来源状态为 `queued`、`running`、`success`、
`empty`、`failed`、`cancelled` 或 `timed_out`。`partial` 表示至少一个来源
失败，但成功来源仍可生成结果。

结果 JSON 的核心字段：

```text
job_id, status, is_demo, query, summary, sources, papers, citations,
authors, venues, keywords, trend, graphs, suggestions, diagnostics,
generated_at
```

`graphs.keywords` 和 `graphs.citations` 都使用 `nodes`、`edges`、
`metadata` 表结构，不直接序列化 NetworkX 对象。`is_demo=true` 表示数据来自
`tests/fixtures/sample_papers.json` 和 `sample_citations.json`，不是在线检索。

输入校验失败返回 `422`，错误体包含中文字段定位：

```json
{
  "detail": {
    "code": "validation_error",
    "message": "请求参数校验失败，请检查以下字段",
    "errors": [{"field": "topic", "message": "研究主题不能为空"}]
  }
}
```

任务记录默认写入 `data/jobs/`，任务专属报告写入
`data/jobs/{job_id}/reports/`。服务重启后，已完成任务可按原 `job_id`
读取结果和报告；启动时发现的未完成任务会标记为失败并记录中断原因。

`web/static/dist/` 是 React 构建产物的预留目录。存在 `index.html` 时，
非 `/api` 路径会 fallback 到该文件；当前批次没有实现 React。

界面可配置研究主题、起止年份、数据来源和每源返回上限。提交后，系统并行调用所选 Adapter，记录每个来源的成功、空结果或失败状态，再对成功返回的论文执行去重和分析。

Semantic Scholar 可选使用服务端 API Key。Key 只从进程环境读取或由调用方显式传入，不写入缓存和报告：

```powershell
$env:S2_API_KEY = "your-key"
streamlit run app.py
```

Semantic Scholar 使用相关度优先检索，最多返回前 1,000 条，再在结果内按引用数排序。默认不请求嵌套 `references`；如直接调用 Adapter，可使用 `include_references=True` 开启。该选项会增加响应体积和请求成本，普通主题检索不建议默认开启。

Crossref 按 1,000 条一页分页抓取，每页独立缓存；达到请求上限或 Crossref 报告的总量后停止，不会把单页上限当作完整结果。

如果本机已有其他服务占用 8501，可显式指定端口：

```powershell
python -m streamlit run app.py --server.port 8502
```

## 测试

```powershell
cd code
python -m pytest
python -m compileall src web app.py
```

单元测试全部使用注入的 fake fetcher、临时缓存或本地 fixture，不访问真实网络。Streamlit 首屏、部分来源失败、全失败和视图切换使用内置 `streamlit.testing.v1.AppTest` 覆盖。

Batch 12 的离线端到端流程由 `tests/test_pipeline.py` 和 `tests/test_export.py` 覆盖，固定输入为 `tests/fixtures/sample_papers.json` 与 `tests/fixtures/sample_citations.json`。

Batch 15 的 API 与任务测试由 `tests/test_web_api.py` 和
`tests/test_web_jobs.py` 覆盖，包括成功、部分失败、全失败、取消、超时、
服务重启恢复、离线 demo、报告下载、中文校验和 SPA fallback。

## 报告导出

检索成功后，工作台提供“导出 Markdown”和“导出 CSV”按钮。两种格式都来自同一个 `PipelineResult`，统计口径一致。

代码接口：

```python
from src.pipeline import run_pipeline
from src.utils.export import export_report

result = run_pipeline(...)
markdown_path = export_report(result, "markdown")
csv_path = export_report(result, "csv")
```

不支持其他格式时，`export_report` 会抛出明确的 `ValidationError`，提示仅支持 Markdown 和 CSV。

## 研究方向演示

以下三个方向可直接在 Streamlit 工作台中复现：

1. `software testing`
2. `microservice reliability`
3. `cloud native security`

每个方向建议使用 2018-2026 年、四源启用、每源 20 条以内的小样本配置；如需扩大规模，可逐步提高每源上限并观察来源失败状态。Batch 12 未执行 3 个方向的正式大规模采集，真实 API 的限流、503 和超时仍可能影响单次结果。

离线复现命令：

```powershell
cd code
python -m pytest tests/test_pipeline.py tests/test_export.py
```

该命令使用本地 fixture 完成一次端到端流程，并验证 Markdown/CSV 报告可重新读取且统计一致。

## 目录

```text
code/
├── app.py
├── requirements.txt
├── web/                  # FastAPI、后台任务、序列化与 SPA 静态目录
│   ├── app.py
│   ├── jobs.py
│   ├── schemas.py
│   └── serializers.py
├── src/
│   ├── apis/             # 四源 Adapter 与多源 aggregator
│   ├── models/           # Paper / Author / Venue / Keyword / Citation
│   ├── processing/       # 归一化、作者对齐、去重
│   ├── analysis/         # 关键词、趋势、图分析和选题建议
│   └── visualization/    # 图表、稳定 rerun 分析状态
└── tests/
```

## 数据与失败处理

- 各 Adapter 先缓存成功响应，再解析为统一 `Paper`。
- `fetch_papers` 保留逐源返回数量、空结果和失败异常，不把失败当成空结果。
- 部分来源失败时，统计明确标注只基于成功来源；全部失败时返回可查询的失败结果。
- 年度趋势不把缺失年份补成 0。
- 关键词图只展示连接度和覆盖度较高的一部分节点；悬停可查看完整指标。
- 关键词图复用一次关键词抽取，每篇最多使用 10 个词项，并要求共现边至少覆盖 2 篇论文；实际规模记录在 `keyword_graph_stats`。
- 引用图方向为“引用论文 -> 被引论文”，仅展示能够匹配到当前结果集论文 ID 的引用边。
- “引用记录数”和“引用图唯一边数”分开统计；未匹配记录及原因进入 `PipelineResult` 和导出报告。

## 前端验收说明

Batch 12 对工作台做了压缩布局、单层表单容器、可自动换行的指标行与导出按钮组，并优化移动端间距。复核方式为 `AppTest`、DOM 可见性和 Batch 11 已有桌面/移动截图。当前会话的截图二进制无法稳定落盘，因此未生成新的 Batch 12 截图文件，未伪造截图证据。

## 已知限制

- 引用边取决于来源响应是否包含可匹配的 `reference`、`references` 或 `referenced_works` 字段；Semantic Scholar 的 `references` 字段默认关闭，因为嵌套数据会增加请求成本。
- React 前端尚未实现；Batch 16 将消费本批 JSON API 和静态 fallback。
- 取消任务会立即停止 API 等待，但已经发出的底层 HTTP 请求可能运行到自身的超时边界；迟到结果不会覆盖取消状态。
- 任务执行器是单进程线程池。多进程部署需要把任务队列和 `data/jobs/` 锁替换为共享队列/数据库方案。
- 真实学术 API 的连通性、限流时序和大样本字段漂移仍需在具备网络条件时手动验证。
- 当前统计和图分析面向单次交互式检索，尚未加入正式实验数据规模基准。
- 三个研究方向已提供可复现入口，但未执行正式 500-2000 篇规模实验。
- Batch 12 新增截图未落盘，前端复核依赖 AppTest、DOM 可见性与 Batch 11 既有截图。
