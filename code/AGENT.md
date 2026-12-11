# code/AGENT.md — 代码开发标准

## 1. 代码目标

`code/` 目录实现一个可运行的多源学术文献趋势分析与选题辅助平台。代码必须做到：

1. API 数据可采集；
2. 数据结构统一；
3. 去重结果可靠；
4. 分析结果可解释；
5. 前端界面美观且可演示；
6. 测试可重复；
7. 项目可复现。

## 2. 推荐目录结构

```text
code/
├── AGENT.md
├── README.md
├── requirements.txt
├── app.py
├── config/
│   └── settings.yaml
├── src/
│   ├── apis/
│   │   ├── crossref.py
│   │   ├── openalex.py
│   │   ├── semantic_scholar.py
│   │   └── arxiv.py
│   ├── models/
│   │   └── paper.py
│   ├── processing/
│   │   ├── normalize.py
│   │   ├── deduplicate.py
│   │   └── author_align.py
│   ├── analysis/
│   │   ├── keywords.py
│   │   ├── trends.py
│   │   ├── citation_graph.py
│   │   └── topic_suggestion.py
│   ├── visualization/
│   │   └── charts.py
│   └── utils/
│       ├── cache.py
│       ├── logging.py
│       └── export.py
├── tests/
│   ├── test_normalize.py
│   ├── test_deduplicate.py
│   ├── test_trends.py
│   └── test_topic_suggestion.py
└── data/
    ├── cache/
    └── output/
```

## 3. 技术栈

| 层次 | 技术 |
|---|---|
| 主界面 | React + TypeScript + Vite + FastAPI |
| legacy 界面 | Streamlit |
| 数据处理 | pandas |
| 图分析 | NetworkX |
| 可视化 | Plotly |
| 存储 | SQLite / Parquet |
| 请求 | requests / httpx |
| 测试 | pytest |

## 4. 开发顺序

### 阶段 1：基础数据层

1. 定义统一数据模型；
2. 实现 Crossref Adapter；
3. 实现 OpenAlex Adapter；
4. 实现缓存和重试；
5. 实现字段归一化；
6. 实现基础去重。

### 阶段 2：扩展数据源

1. 接入 Semantic Scholar；
2. 接入 arXiv；
3. 统一四个数据源的字段映射；
4. 输出来源覆盖率和缺失率报告。

### 阶段 3：分析层

1. 关键词提取；
2. 年度论文数量统计；
3. 关键词共现图；
4. 引用网络；
5. 核心论文识别；
6. 选题建议生成。

### 阶段 4：前端层

1. 检索页；
2. 数据概览页；
3. 趋势图页；
4. 关键词图谱页；
5. 引用网络页；
6. 选题建议页；
7. 报告导出页。

## 5. 接口设计标准

每个模块必须暴露清晰接口，不做隐藏耦合。

```text
fetch_papers(topic, start_year, end_year, source) -> list[Paper]
normalize_paper(raw, source) -> Paper
deduplicate_papers(papers) -> list[Paper]
extract_keywords(papers) -> list[Keyword]
analyze_trends(papers) -> TrendReport
build_keyword_graph(papers) -> Graph
build_citation_graph(papers) -> Graph
recommend_topics(...) -> list[TopicSuggestion]
export_report(result, format) -> file
```

## 6. 数据质量要求

1. DOI 统一为小写；
2. 年份必须为整数；
3. 作者列表必须可序列化；
4. 摘要允许为空；
5. 来源必须保留；
6. 原始 API 响应必须可缓存；
7. 去重前后数量必须可追溯。

## 7. 测试要求

每个核心模块至少包含以下测试：

| 模块 | 必测内容 |
|---|---|
| 归一化 | 字段缺失、年份异常、作者格式不一致 |
| 去重 | DOI 重复、题名重复、不同论文相似题名 |
| 作者对齐 | 同名不同人、同人不同写法 |
| 趋势分析 | 年份缺失、空数据、论文数量为 0 |
| 图分析 | 空图、孤立节点、超大度数节点 |
| 选题建议 | 无足够论文、只有一个关键词、推荐结果是否可解释 |
| 前端 | 空数据、加载中、API 失败、导出失败 |

## 8. 前端质量标准

1. **信息结构清楚**  
   首页必须能回答“这个系统做什么”和“我现在该怎么用”。

2. **不堆功能**  
   只展示和选题分析直接相关的内容。

3. **图表美观**  
   趋势图、共现图、引用网络要有清晰标题、坐标轴、图例和交互提示。

4. **空状态友好**  
   没有数据时提示用户先检索，而不是显示空白页。

5. **异常状态清楚**  
   API 失败、限流、数据不足时必须显示明确原因。

6. **响应及时**  
   长时间任务必须有进度提示。

7. **视觉风格统一**  
   使用统一配色、卡片、标题和间距，不做花哨装饰。

## 9. 逻辑自检清单

每次写完代码后必须检查：

1. 是否存在重复统计；
2. 是否会把不同论文误判为同一篇；
3. 是否会漏掉没有 DOI 的论文；
4. 是否会因为 API 限流导致空结果；
5. 是否会把缺失年份当作 0 年；
6. 是否会生成空图或死循环；
7. 是否会让选题建议没有依据；
8. 是否会缓存错误数据；
9. 是否把中文和英文关键词混在一起比较；
10. 是否引入了无关功能或依赖。

## 10. 提交标准

每次提交前必须完成：

1. `pytest` 通过；
2. `npm run typecheck`、`npm test` 和 `npm run build` 通过；
3. `python -m pytest` 通过；Streamlit legacy 入口仅做必要烟测；
3. 无未处理的空数据异常；
4. 无明显性能问题；
5. 无冗余功能；
6. 文档已同步更新；
7. 代码中无临时调试输出；
8. 无硬编码 API Key；
9. 无不可复现的随机结果；
10. 无未说明的假设。
