# 数据模型与接口规范

## 1. 统一数据模型

本项目所有 API 结果必须统一映射到以下五类实体。字段类型一旦确定，不允许各模块自行另造。

### 1.1 `Paper`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `paper_id` | `str` | 是 | 系统内部唯一 ID |
| `doi` | `str | None` | 否 | DOI，统一小写 |
| `title` | `str` | 是 | 论文题名 |
| `year` | `int | None` | 否 | 发表年份 |
| `venue` | `str | None` | 否 | 期刊或会议 |
| `authors` | `list[str]` | 是 | 作者列表 |
| `keywords` | `list[str]` | 是 | 关键词列表，允许为空 |
| `abstract` | `str | None` | 否 | 摘要 |
| `citation_count` | `int` | 否 | 被引数，默认 0 |
| `source` | `list[str]` | 是 | 来源 API 列表 |
| `raw` | `dict` | 是 | 原始返回数据 |

### 1.2 `Author`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `author_id` | `str` | 是 | 系统内部作者 ID |
| `name` | `str` | 是 | 作者姓名 |
| `aliases` | `list[str]` | 是 | 其他写法 |
| `affiliation` | `str | None` | 否 | 机构 |
| `paper_ids` | `list[str]` | 是 | 关联论文 ID |
| `source` | `list[str]` | 是 | 来源 API |

### 1.3 `Venue`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `venue_id` | `str` | 是 | 期刊或会议 ID |
| `name` | `str` | 是 | 名称 |
| `paper_ids` | `list[str]` | 是 | 关联论文 ID |
| `paper_count` | `int` | 是 | 论文数量 |
| `average_citation_count` | `float` | 是 | 平均被引数 |

### 1.4 `Keyword`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `keyword_id` | `str` | 是 | 关键词 ID |
| `term` | `str` | 是 | 关键词 |
| `paper_ids` | `list[str]` | 是 | 出现该关键词的论文 ID |
| `frequency_by_year` | `dict[int, int]` | 是 | 年份到出现次数的映射 |
| `growth_rate` | `float | None` | 否 | 近年增长率 |

### 1.5 `Citation`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `citation_id` | `str` | 是 | 引用关系 ID |
| `source_paper_id` | `str` | 是 | 被引论文 ID |
| `target_paper_id` | `str` | 是 | 引用论文 ID |
| `source` | `str` | 是 | 来源 API |

## 2. 核心接口

### 2.1 数据采集

```text
fetch_papers(
    topic: str,
    start_year: int,
    end_year: int,
    sources: list[str],
    limit_per_source: int
) -> list[Paper]
```

**要求**

1. `topic` 不能为空；
2. `start_year <= end_year`；
3. `sources` 必须是支持的 API 名；
4. 每个来源的请求数量必须有限制；
5. 返回结果必须带 `source` 和 `raw`。

### 2.2 字段归一化

```text
normalize_paper(
    raw: dict,
    source: str
) -> Paper
```

**要求**

1. DOI 小写；
2. 年份转成 `int`，无法解析时置为 `None`；
3. 作者列表去空字符串；
4. 关键词统一小写；
5. 不丢掉原始返回数据。

### 2.3 去重

```text
deduplicate_papers(
    papers: list[Paper]
) -> DeduplicateResult
```

**返回结构**

```text
DeduplicateResult:
    unique_papers: list[Paper]
    duplicate_groups: list[list[str]]
    total_count: int
    unique_count: int
    duplicate_count: int
```

**规则**

1. DOI 完全一致：合并；
2. DOI 缺失但题名和年份一致：合并；
3. 题名相似且至少一名作者一致：合并；
4. 无法确定：保留为疑似重复；
5. 合并时保留所有 `source`。

### 2.4 关键词提取

```text
extract_keywords(
    papers: list[Paper],
    top_n: int = 50
) -> list[Keyword]
```

**要求**

1. 关键词来源包括论文自带关键词、题名和摘要；
2. 去除停用词；
3. 统一词形；
4. 保留年份信息；
5. `top_n` 只影响返回数量，不影响统计过程。

### 2.5 趋势分析

```text
analyze_trends(
    papers: list[Paper],
    keywords: list[Keyword]
) -> TrendReport
```

**返回结构**

```text
TrendReport:
    papers_by_year: dict[int, int]
    keyword_frequency_by_year: dict[str, dict[int, int]]
    rising_keywords: list[str]
    stable_keywords: list[str]
    declining_keywords: list[str]
```

### 2.6 图构建

```text
build_keyword_graph(papers: list[Paper]) -> nx.Graph
build_citation_graph(citations: list[Citation]) -> nx.DiGraph
```

**要求**

1. 关键词图为无向图；
2. 引用网络为有向图；
3. 节点和边必须携带属性；
4. 空数据返回空图；
5. 不把缺失字段当作 0。

### 2.7 选题建议

```text
recommend_topics(
    trend_report: TrendReport,
    keyword_graph: nx.Graph,
    citation_graph: nx.DiGraph,
    papers: list[Paper],
    top_n: int = 5
) -> list[TopicSuggestion]
```

**返回结构**

```text
TopicSuggestion:
    title: str
    keywords: list[str]
    representative_paper_ids: list[str]
    trend_evidence: str
    reason: str
    confidence: float
```

**要求**

1. 每条建议必须有代表论文；
2. 每条建议必须说明趋势依据；
3. `confidence` 只能来自可解释指标；
4. 数据不足时不生成建议，而是返回空列表并说明原因。

## 3. 数据流约束

1. API 原始数据必须先缓存再解析；
2. 解析失败要记录，不得直接丢弃；
3. 去重前后的数量必须保留；
4. 图构建必须基于去重后的论文；
5. 选题建议必须基于去重后的数据；
6. 前端不得直接消费原始 API 响应。
