# 多源学术 API 文献趋势分析与选题辅助平台

## 当前状态

Batch 1-14 已完成。当前系统支持：

1. Crossref、OpenAlex、Semantic Scholar 和 arXiv 四源检索；
2. 统一论文模型、保守去重和来源追溯；
3. 年度趋势、关键词抽取、关键词共现和论文引用网络；
4. 基于明示指标的可解释选题线索；
5. Streamlit 检索工作台、逐源失败状态和分析视图；
6. Markdown 与 CSV 报告导出；
7. 本地 fixture 的离线端到端演示。

Batch 14 已补齐分页 Adapter、逐源 Pipeline 状态、作者/期刊主结果和引用口径诊断。

## 环境与运行

要求 Python 3.11+。

```powershell
cd code
python -m pip install -r requirements.txt
streamlit run app.py
```

默认浏览器地址为 `http://localhost:8501`。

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
python -m compileall src app.py
```

单元测试全部使用注入的 fake fetcher、临时缓存或本地 fixture，不访问真实网络。Streamlit 首屏、部分来源失败、全失败和视图切换使用内置 `streamlit.testing.v1.AppTest` 覆盖。

Batch 12 的离线端到端流程由 `tests/test_pipeline.py` 和 `tests/test_export.py` 覆盖，固定输入为 `tests/fixtures/sample_papers.json` 与 `tests/fixtures/sample_citations.json`。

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
- 当前 UI 没有 Key 输入框；Semantic Scholar Key 通过服务端 `S2_API_KEY` 环境变量或 Adapter 参数提供。
- 真实学术 API 的连通性、限流时序和大样本字段漂移仍需在具备网络条件时手动验证。
- 当前统计和图分析面向单次交互式检索，尚未加入正式实验数据规模基准。
- 三个研究方向已提供可复现入口，但未执行正式 500-2000 篇规模实验。
- Batch 12 新增截图未落盘，前端复核依赖 AppTest、DOM 可见性与 Batch 11 既有截图。
