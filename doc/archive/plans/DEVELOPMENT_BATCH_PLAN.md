# 多源学术 API 平台开发 Batch 实施计划

> **执行方式：** 由总调度员按 Batch 1 至 Batch 12 顺序创建独立 Codex 对话。每个对话只执行当前 Batch，完成后提交；总调度员核验提交、工作树状态与测试结果后，才能启动下一 Batch。

**目标：** 从当前仅有文档和目录约定的状态开始，完成一个可运行、可测试、可演示、可同步到 GitHub 的多源学术文献趋势分析与选题辅助平台。

**架构：** 采用 Python 分层结构，依次完成统一数据模型、四个学术 API Adapter、字段归一化、去重与作者对齐、关键词/趋势/图谱分析、选题建议、Streamlit 界面和报告导出。所有网络请求先缓存再解析，前端只消费标准化后的数据。

**技术栈：** Python 3.11+、requests、pandas、NetworkX、Plotly、Streamlit、rapidfuzz、pytest。

**权威规格：**
- `AGENT.md`
- `doc/PROJECT_STATUS.md`
- `doc/archive/plans/PLAN.md`
- `doc/archive/design/DATA_MODEL_AND_INTERFACE_SPEC.md`
- `doc/archive/plans/IMPLEMENTATION_PLAN.md`
- `doc/DEVELOPMENT_WORKFLOW.md`
- `doc/SKILL_EXECUTION_GUIDE.md`

## 全局约束

1. 项目源码根目录为 `F:\vscode code\毕业设计\云端api选题`。
2. GitHub 远端为 `https://github.com/jeglag123/graduate.git`，默认分支为 `main`。
3. 每个 Batch 使用一个独立 Codex 对话，只处理当前 Batch。
4. 每个 Batch 先写或更新测试，再实现最小可用版本。
5. 每个 Batch 只在最后开启一次双子代理 Reviewer；Reviewer 发现的问题必须在同一 Batch 内修复。
6. 每个 Batch 必须运行本 Batch 相关测试，并运行完整 `pytest`。
7. 每个 Batch 必须更新 `doc/archive/history/BATCH_STATUS.md`，记录完成内容、验证命令、提交哈希和遗留项。
8. 每个 Batch 完成后必须提交，工作树必须干净。
9. 不接入用户系统、评论、收藏、消息通知等无关功能。
10. 不把缺失年份当作 0；不把 API 失败当作空结果；不缓存错误响应。
11. 单元测试不得依赖真实网络。需要真实 API 的检查必须放入可跳过的集成测试或手动验证说明。
12. 第一版只做统计分析、图分析和文本相似度，不引入深度学习模型。
13. 前端使用中文界面，学术数据字段可保留英文。
14. 选题建议只提供趋势线索，不声称“自动发现研究空白”。
15. 任何提交前都必须完成：测试通过、文档同步、无秘钥、无临时调试输出、无无关改动。

## Review Focus

1. API 返回空结果、限流、超时、字段缺失时，系统应给出可追溯状态，而不是静默视为成功。
2. DOI 缺失、题名相近、作者同名时，去重应保守，避免把不同论文错误合并。
3. 年份缺失、空论文列表、单篇论文、孤立节点和空图都必须有稳定可解释的结果。
4. 中英文关键词、大小写、标点和重复来源不能导致重复统计。
5. 前端加载、空态、错误态和部分图表失败不能使整页崩溃。

## Batch 总表

| Batch | 范围 | 主要交付物 | 依赖 |
|---|---|---|---|
| 1 | 工程骨架与统一模型 | 包结构、配置、五个实体模型、基础测试 | 无 |
| 2 | Crossref Adapter 与缓存 | Crossref 采集、缓存、重试、离线测试 | 1 |
| 3 | OpenAlex Adapter | 分页、限流、引用信息、离线测试 | 1、2 |
| 4 | 字段归一化与作者对齐 | 统一字段映射、作者保守合并、测试 | 1、2、3 |
| 5 | 论文去重 | DOI/题名年份/模糊作者规则、重复组、测试 | 1、4 |
| 6 | Semantic Scholar Adapter | 高被引检索、分页、限流、失败记录、测试 | 1、2 |
| 7 | arXiv Adapter | Atom 解析、日期过滤、预印本模型映射、测试 | 1、4 |
| 8 | 关键词与趋势分析 | 关键词抽取、年度频次、趋势分类、测试 | 1、5 |
| 9 | 关键词共现图与引用网络 | 图构建、中心性、PageRank、空图处理、测试 | 1、5、7 |
| 10 | 选题建议 | 可解释建议、代表论文、数据不足提示、测试 | 8、9 |
| 11 | Streamlit 主界面 | 检索、概览、趋势、图谱、建议页面 | 2-10 |
| 12 | 导出、端到端验收与交付 | Markdown/CSV 导出、集成测试、README、演示流程 | 1-11 |

## 执行顺序

严格按以下顺序执行，不并行、不跳批：

```text
1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11 → 12
```

若当前 Batch 因外部认证或网络条件无法完成真实 API 集成，允许使用可注入的请求层和离线测试完成实现；真实接口验证写成明确的待验证项，不能伪造成功。

---

## Batch 1：工程骨架与统一数据模型

**目标：** 建立可安装、可测试的 Python 工程骨架，并实现五类统一实体模型。

**文件：**
- 创建：`code/requirements.txt`
- 创建：`code/src/__init__.py`
- 创建：`code/src/models/__init__.py`
- 创建：`code/src/models/paper.py`
- 创建：`code/src/models/author.py`
- 创建：`code/src/models/venue.py`
- 创建：`code/src/models/keyword.py`
- 创建：`code/src/models/citation.py`
- 创建：`code/src/utils/__init__.py`
- 创建：`code/src/utils/errors.py`
- 创建：`code/data/cache/.gitkeep`
- 创建：`code/data/output/.gitkeep`
- 创建：`code/tests/__init__.py`
- 创建：`code/tests/test_models.py`
- 修改：`code/README.md`

**接口：**
- `Paper(paper_id, doi, title, year, venue, authors, keywords, abstract, citation_count, source, raw)`
- 五类模型均提供 `to_dict()` 与 `from_dict()`。
- 缺失可选字段为 `None`，列表字段默认空列表，`citation_count` 默认 0。

**验收：**
1. Crossref、OpenAlex、Semantic Scholar、arXiv 的来源字符串均可保存。
2. 五类模型可 JSON 往返序列化。
3. 空作者、空关键词、缺失 DOI、缺失年份不会崩溃。
4. `pytest` 全部通过。

---

## Batch 2：Crossref Adapter、缓存与重试

**目标：** 实现 Crossref 主题检索，并建立后续 Adapter 可复用的请求缓存与重试基础。

**文件：**
- 创建：`code/src/apis/__init__.py`
- 创建：`code/src/apis/crossref.py`
- 创建：`code/src/utils/cache.py`
- 创建：`code/tests/test_cache.py`
- 创建：`code/tests/test_crossref.py`
- 修改：`code/src/models/__init__.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `fetch_crossref_papers(topic: str, start_year: int, end_year: int, limit: int) -> list[Paper]`
- 请求层必须可注入，测试使用 fake session 或 fake transport。

**验收：**
1. 校验主题、年份范围和非正数 limit。
2. 正确发送主题、年份与数量参数。
3. 成功响应先写缓存，再解析为 `Paper`。
4. 429、5xx 和超时有有限重试；最终失败抛出明确异常。
5. 空 `items` 返回空列表，不崩溃。
6. 测试不访问真实网络。

---

## Batch 3：OpenAlex Adapter

**目标：** 接入 OpenAlex，支持分页、引用计数、作者机构和来源追溯。

**文件：**
- 创建：`code/src/apis/openalex.py`
- 创建：`code/tests/test_openalex.py`
- 修改：`code/src/apis/__init__.py`
- 修改：`code/src/utils/cache.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `fetch_openalex_papers(topic: str, start_year: int, end_year: int, limit: int) -> list[Paper]`

**验收：**
1. 正确生成 filter、分页和每页数量参数。
2. 限制总返回数量不超过 `limit`。
3. 保留引用数、作者/机构和原始响应。
4. 处理空结果、分页不完整、429 和 5xx。
5. 测试不访问真实网络。

---

## Batch 4：字段归一化与作者对齐

**目标：** 将各来源记录映射成规范字段，并用保守规则生成作者实体。

**文件：**
- 创建：`code/src/processing/__init__.py`
- 创建：`code/src/processing/normalize.py`
- 创建：`code/src/processing/author_align.py`
- 创建：`code/tests/test_normalize.py`
- 创建：`code/tests/test_author_align.py`
- 修改：`code/src/models/author.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `normalize_paper(raw: dict, source: str) -> Paper`
- `align_authors(papers: list[Paper]) -> list[Author]`
- `align_authors(..., allow_fuzzy: bool = True)` 可保留疑似同一作者信息，但只能合并“姓名完全一致且机构一致”的记录。

**验收：**
1. DOI 小写，空白 DOI 置为 `None`。
2. 年份可转换时转整数，否则 `None`。
3. 作者、关键词、来源清洗为空值安全列表。
4. 不丢失原始数据。
5. 同名不同机构不合并；姓名写法不同只标记疑似，不强行合并。
6. 支持四个来源的字段差异。

---

## Batch 5：论文去重与质量报告

**目标：** 实现可解释、可追溯的论文去重，并保留重复来源信息。

**文件：**
- 创建：`code/src/processing/deduplicate.py`
- 创建：`code/tests/test_deduplicate.py`
- 修改：`code/src/models/paper.py`
- 修改：`code/src/processing/__init__.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `deduplicate_papers(papers: list[Paper]) -> DeduplicateResult`
- `DeduplicateResult` 至少包含 `unique_papers`、`duplicate_groups`、`total_count`、`unique_count`、`duplicate_count`、`duplicate_rate`。

**验收：**
1. DOI 完全一致优先合并。
2. 无 DOI 时题名标准化后完全一致且年份一致才合并。
3. 模糊题名仅在规范性题名高度相似、年份一致且至少一名作者一致时合并。
4. 合并后保留所有来源。
5. 不同论文不会因为常见短题名被错误合并。
6. 重复组稳定可追溯。

---

## Batch 6：Semantic Scholar Adapter

**目标：** 接入 Semantic Scholar，获取论文元数据、引用数和高被引结果。

**文件：**
- 创建：`code/src/apis/semantic_scholar.py`
- 创建：`code/tests/test_semantic_scholar.py`
- 修改：`code/src/apis/__init__.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `fetch_semantic_scholar_papers(topic, start_year, end_year, limit, api_key=None) -> list[Paper]`

**验收：**
1. 支持可选 API Key，但不得硬编码。
2. 正确处理分页、年份过滤和数量上限。
3. 429 有有限重试，认证失败和参数错误给出明确异常。
4. 空结果返回空列表。
5. 测试不访问真实网络。

---

## Batch 7：arXiv Adapter

**目标：** 接入 arXiv Atom API，补充预印本数据。

**文件：**
- 创建：`code/src/apis/arxiv.py`
- 创建：`code/tests/test_arxiv.py`
- 创建：`code/tests/fixtures/arxiv_sample.xml`
- 修改：`code/src/apis/__init__.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `fetch_arxiv_papers(topic, start_year, end_year, limit) -> list[Paper]`

**验收：**
1. 使用 XML 解析器解析 Atom，不使用脆弱字符串切分。
2. 正确提取 title、summary、authors、published、id 和 categories。
3. 无 DOI 时保留 `None`，`paper_id` 稳定。
4. 按年份过滤并限制数量。
5. 空 feed、畸形 entry 和 XML 错误有明确处理。
6. 测试使用本地 fixture。

---

## Batch 8：关键词抽取与年度趋势分析

**目标：** 从论文文本提取可解释关键词，并统计年度变化。

**文件：**
- 创建：`code/src/analysis/__init__.py`
- 创建：`code/src/analysis/keywords.py`
- 创建：`code/src/analysis/trends.py`
- 创建：`code/src/analysis/stopwords.py`
- 创建：`code/tests/test_keywords.py`
- 创建：`code/tests/test_trends.py`
- 修改：`code/src/models/keyword.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `extract_keywords(papers: list[Paper], top_n: int = 50) -> list[Keyword]`
- `analyze_trends(papers: list[Paper], keywords: list[Keyword]) -> TrendReport`

**验收：**
1. 关键词来源包括自带关键词、题名和摘要。
2. 统一大小写、标点和常见词形；停用词可维护。
3. 统计年度论文数与关键词年度频次。
4. 分类 rising、stable、declining，并给出可解释阈值。
5. 空数据、缺失年份和单年数据不崩溃。
6. `top_n` 不改变底层统计结果。

---

## Batch 9：关键词共现图与引用网络

**目标：** 构建两类图并计算核心节点指标。

**文件：**
- 创建：`code/src/analysis/citation_graph.py`
- 创建：`code/src/analysis/keyword_graph.py`
- 创建：`code/src/analysis/graph_metrics.py`
- 创建：`code/tests/test_graph.py`
- 修改：`code/src/models/citation.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `build_keyword_graph(papers: list[Paper]) -> nx.Graph`
- `build_citation_graph(citations: list[Citation]) -> nx.DiGraph`
- `compute_graph_metrics(graph) -> GraphMetrics`

**验收：**
1. 关键词图为无向加权图，引用图为有向图。
2. 节点和边带可追溯属性。
3. 计算 degree centrality 与 PageRank。
4. 空图、孤立节点、单节点图稳定。
5. 缺失引用 ID 不会被误连。
6. 可导出节点表和边表供前端使用。

---

## Batch 10：可解释选题建议

**目标：** 基于趋势、图谱和代表论文生成可解释选题线索。

**文件：**
- 创建：`code/src/analysis/topic_suggestion.py`
- 创建：`code/tests/test_topic_suggestion.py`
- 修改：`code/src/analysis/__init__.py`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `recommend_topics(trend_report, keyword_graph, citation_graph, papers, top_n=5) -> list[TopicSuggestion]`
- `explain_suggestion_readiness(...) -> list[str]`

**验收：**
1. 数据充分时输出至少 3 条建议。
2. 每条建议包含关键词、代表论文、趋势依据、理由和 0-1 的置信度。
3. 置信度只能由频次、增长率、中心性、引用数等明示指标计算。
4. 数据不足时返回空列表，并能说明缺失条件。
5. 不出现“自动发现研究空白”等过度承诺。
6. 同一输入的输出顺序稳定。

---

## Batch 11：Streamlit 主界面

**目标：** 完成可实际操作的检索、概览、趋势、图谱和选题建议界面。

**文件：**
- 创建：`code/app.py`
- 创建：`code/src/visualization/__init__.py`
- 创建：`code/src/visualization/charts.py`
- 创建：`code/src/apis/aggregator.py`
- 创建：`code/tests/test_charts.py`
- 创建：`code/tests/test_app_helpers.py`
- 修改：`code/src/*/__init__.py`
- 修改：`code/README.md`
- 修改：`doc/archive/history/BATCH_STATUS.md`

**接口：**
- `fetch_papers(topic, start_year, end_year, sources, limit_per_source) -> MultiSourceFetchResult`
- 图表函数只接收标准化数据，不直接解析原始 API 响应。

**验收：**
1. 首页为可用的检索工作台，不做营销式落地页。
2. 支持主题、年份、来源和每源数量配置。
3. 展示来源覆盖、去重统计、年度趋势、关键词图、引用网络和选题建议。
4. 空态、加载态、部分来源失败和全失败状态清晰。
5. 单图错误不会导致整页崩溃。
6. 图表有标题、坐标轴、图例或明确交互说明。
7. 中文窄屏下文字不重叠。
8. Streamlit 启动 smoke test 通过。

---

## Batch 12：报告导出、全链路验收与交付

**目标：** 完成导出、集成测试、演示材料入口和最终工程验收。

**文件：**
- 创建：`code/src/utils/export.py`
- 创建：`code/src/pipeline.py`
- 创建：`code/tests/test_export.py`
- 创建：`code/tests/test_pipeline.py`
- 创建：`code/tests/fixtures/sample_papers.json`
- 创建：`code/tests/fixtures/sample_citations.json`
- 修改：`code/app.py`
- 修改：`code/requirements.txt`
- 修改：`code/README.md`
- 修改：`README.md`
- 修改：`doc/archive/history/BATCH_STATUS.md`
- 修改：`doc/PROJECT_STATUS.md`

**接口：**
- `run_pipeline(...) -> PipelineResult`
- `export_report(result, format: str) -> Path`
- 支持 Markdown 和 CSV；其他格式给出明确不支持提示。

**验收：**
1. 使用本地 fixture 完成一次离线端到端流程。
2. Markdown 与 CSV 导出可被重新读取，内容与统计一致。
3. 记录至少 3 个研究方向的演示命令或实验方案。
4. 完整 `pytest` 通过。
5. `python -m compileall code/src code/app.py` 通过。
6. Streamlit 启动 smoke test 通过。
7. README 包含安装、运行、测试、目录和已知限制。
8. 工作树干净，Git 提交已同步到远端 `main`。

---

## 每个 Batch 的执行与验收流程

1. 读取根 `AGENT.md`、`doc/PROJECT_STATUS.md`、本计划对应 Batch 和直接相关规格。
2. 检查 `git status --short --branch`，保留无关改动。
3. 确认当前工作树干净后才开始；若不干净，先判断是否属于上一 Batch。
4. 写失败测试或可重复验证用例。
5. 实现最小可用版本。
6. 运行当前测试和完整 `pytest`。
7. 更新 BATCH_STATUS.md，写入实际命令和结果。
8. 最后只开启一次双子代理 Reviewer。
9. 修复 Reviewer 确认的问题并重新验证。
10. 提交当前 Batch。
11. 报告完成内容、文件、验证证据、提交哈希和遗留项。
12. 总调度员核验提交与工作树，再创建下一 Batch 对话。

## 远端同步策略

1. 本地仓库位于 `F:\vscode code\毕业设计\云端api选题`。
2. 每个 Batch 提交后由总调度员执行 `git push origin main`。
3. 推送失败时先保留本地提交，不执行 force push。
4. 若远端在初始化后出现新提交，先拉取并解决，不覆盖远端历史。
5. 最终必须确认 `git status --short --branch` 干净，且本地 `main` 与 `origin/main` 一致。

