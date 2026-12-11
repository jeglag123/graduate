# 多源学术 API 平台实施计划

## 0. 必读规范

执行本计划前，必须先读：

1. 根目录 `AGENT.md`；
2. `doc/AGENT.md`；
3. `code/AGENT.md`；
4. `doc/DATA_MODEL_AND_INTERFACE_SPEC.md`；
5. `doc/SKILL_EXECUTION_GUIDE.md`；
6. `doc/DEVELOPMENT_WORKFLOW.md`。

## 1. 目标

实现一个基于 Crossref、OpenAlex、Semantic Scholar 和 arXiv 的文献趋势分析与选题辅助平台。系统必须完成：

1. 多源论文采集；
2. 数据统一建模；
3. 论文去重；
4. 关键词趋势分析；
5. 引用网络分析；
6. 选题建议生成；
7. Streamlit 可视化界面；
8. 报告导出。

## 2. 总体技术路线

```text
用户输入主题
    ↓
API 采集
    ↓
字段归一化
    ↓
论文去重
    ↓
关键词提取
    ↓
年度趋势分析
    ↓
关键词共现图
    ↓
引用网络
    ↓
选题建议
    ↓
Streamlit 展示
    ↓
报告导出
```

## 3. 任务拆解

### 任务 1：项目骨架与统一数据模型

**目标**

建立项目基础结构和统一实体模型，保证后续所有 API 数据都能落到同一套结构中。

**涉及文件**

- `code/src/models/paper.py`
- `code/src/models/author.py`
- `code/src/models/venue.py`
- `code/src/models/keyword.py`
- `code/src/models/citation.py`

**接口**

```text
Paper(
    paper_id,
    doi,
    title,
    year,
    venue,
    authors,
    keywords,
    abstract,
    citation_count,
    source
)
```

**验收标准**

1. 能表示 Crossref、OpenAlex、Semantic Scholar、arXiv 四类数据；
2. 缺失字段不会导致程序崩溃；
3. 所有模型可序列化为 JSON；
4. `Paper` 的 `source` 字段可追溯。

---

### 任务 2：Crossref API 接入

**目标**

实现 Crossref 论文采集 Adapter。

**涉及文件**

- `code/src/apis/crossref.py`
- `code/src/utils/cache.py`
- `code/tests/test_crossref.py`

**接口**

```text
fetch_crossref_papers(topic, start_year, end_year, limit) -> list[Paper]
```

**验收标准**

1. 能按主题和年份采集论文；
2. 能处理 API 限流；
3. 能处理空结果；
4. 能缓存请求结果；
5. 返回数据可转换为统一 `Paper` 模型。

---

### 任务 3：OpenAlex API 接入

**目标**

实现 OpenAlex 数据源接入，补充引用关系和更完整的机构信息。

**涉及文件**

- `code/src/apis/openalex.py`
- `code/tests/test_openalex.py`

**接口**

```text
fetch_openalex_papers(topic, start_year, end_year, limit) -> list[Paper]
```

**验收标准**

1. 能采集论文元数据；
2. 能获取引用关系；
3. 能保留作者和机构信息；
4. 能与 Crossref 结果统一；
5. 能处理分页和限流。

---

### 任务 4：Semantic Scholar 与 arXiv 接入

**目标**

扩展另外两个数据源，提高数据覆盖度。

**涉及文件**

- `code/src/apis/semantic_scholar.py`
- `code/src/apis/arxiv.py`
- `code/tests/test_semantic_scholar.py`
- `code/tests/test_arxiv.py`

**验收标准**

1. Semantic Scholar 能返回高被引论文和引用信息；
2. arXiv 能返回预印本信息；
3. 四个 API 的输出结构一致；
4. API 失败时能明确记录错误；
5. 每个数据源的覆盖率可统计。

---

### 任务 5：字段归一化与去重

**目标**

把不同 API 的数据统一成标准结构，并完成论文去重。

**涉及文件**

- `code/src/processing/normalize.py`
- `code/src/processing/deduplicate.py`
- `code/tests/test_normalize.py`
- `code/tests/test_deduplicate.py`

**接口**

```text
normalize_paper(raw, source) -> Paper
deduplicate_papers(papers) -> DeduplicateResult
```

**验收标准**

1. DOI 优先去重；
2. 题名 + 年份作为辅助去重；
3. 作者相似度只作为兜底；
4. 保留重复来源记录；
5. 输出去重前后数量和重复率。

---

### 任务 6：关键词提取与年度趋势分析

**目标**

从题名、摘要和关键词字段中提取术语，统计年度趋势。

**涉及文件**

- `code/src/analysis/keywords.py`
- `code/src/analysis/trends.py`
- `code/tests/test_keywords.py`
- `code/tests/test_trends.py`

**接口**

```text
extract_keywords(papers) -> list[Keyword]
analyze_trends(papers) -> TrendReport
```

**验收标准**

1. 能统计年度论文数量；
2. 能计算关键词年度频次；
3. 能识别上升、下降和稳定关键词；
4. 空数据不崩溃；
5. 结果可解释、可导出。

---

### 任务 7：关键词共现图与引用网络

**目标**

构建图结构，识别核心关键词和核心论文。

**涉及文件**

- `code/src/analysis/citation_graph.py`
- `code/src/analysis/keyword_graph.py`
- `code/tests/test_graph.py`

**接口**

```text
build_keyword_graph(papers) -> Graph
build_citation_graph(papers) -> Graph
compute_graph_metrics(graph) -> GraphMetrics
```

**验收标准**

1. 能构建关键词共现图；
2. 能构建引用网络；
3. 能计算度中心性和 PageRank；
4. 能识别核心节点；
5. 空图和孤立节点不崩溃。

---

### 任务 8：选题建议生成

**目标**

基于趋势、关键词和引用网络生成可解释的选题建议。

**涉及文件**

- `code/src/analysis/topic_suggestion.py`
- `code/tests/test_topic_suggestion.py`

**接口**

```text
recommend_topics(trend_report, keyword_graph, citation_graph) -> list[TopicSuggestion]
```

**验收标准**

1. 输出至少 3 条建议；
2. 每条建议附带代表论文；
3. 每条建议说明趋势依据；
4. 不声称自动发现研究空白；
5. 数据不足时给出明确提示。

---

### 任务 9：Streamlit 前端

**目标**

实现一个清晰、美观、可演示的前端界面。

**涉及文件**

- `code/app.py`
- `code/src/visualization/charts.py`
- `code/src/utils/export.py`

**页面**

1. 检索页；
2. 数据概览页；
3. 趋势分析页；
4. 关键词图谱页；
5. 引用网络页；
6. 选题建议页；
7. 报告导出页。

**验收标准**

1. 页面加载正常；
2. 无数据时有友好提示；
3. 图表有标题、坐标轴和图例；
4. API 失败时能显示错误原因；
5. 支持导出 Markdown / CSV；
6. 视觉风格统一；
7. 不做与选题分析无关的冗余功能。

---

### 任务 10：测试、演示与交付

**目标**

完成系统验收和演示材料。

**涉及文件**

- `code/tests/`
- `code/README.md`
- `code/requirements.txt`

**验收标准**

1. 全部测试通过；
2. 系统能完整运行一次演示流程；
3. 至少 3 个研究方向完成实验；
4. 每个方向能输出趋势图和选题建议；
5. 依赖清单完整；
6. README 可让他人复现项目。

## 4. 执行顺序

1. 任务 1
2. 任务 2
3. 任务 3
4. 任务 5
5. 任务 4
6. 任务 6
7. 任务 7
8. 任务 8
9. 任务 9
10. 任务 10

## 5. 最低可交付版本

如果时间不足，最低可交付版本必须包含：

1. Crossref + OpenAlex 两个 API；
2. 统一数据模型；
3. 去重；
4. 年度趋势；
5. 关键词共现；
6. 选题建议；
7. Streamlit 前端；
8. 基本测试。

## 6. 开发检查点

每个任务完成后必须确认：

1. 是否满足验收标准；
2. 是否有逻辑漏洞；
3. 是否引入了无关功能；
4. 是否更新了文档；
5. 是否通过测试；
6. 是否可以进入下一任务。
