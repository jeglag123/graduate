# 多源学术 API 文献趋势分析与选题辅助平台

## 当前状态

Batch 1-11 已完成。当前系统支持：

1. Crossref、OpenAlex、Semantic Scholar 和 arXiv 四源检索；
2. 统一论文模型、保守去重和来源追溯；
3. 年度趋势、关键词抽取、关键词共现和论文引用网络；
4. 基于明示指标的可解释选题线索；
5. Streamlit 检索工作台、逐源失败状态和分析视图。

报告导出、离线端到端演示数据和最终交付文档属于 Batch 12。

## 环境与运行

```powershell
cd code
python -m pip install -r requirements.txt
streamlit run app.py
```

默认浏览器地址为 `http://localhost:8501`。

界面可配置研究主题、起止年份、数据来源和每源返回上限。提交后，系统并行调用所选 Adapter，记录每个来源的成功、空结果或失败状态，再对成功返回的论文执行去重和分析。

## 测试

```powershell
cd code
python -m pytest
python -m compileall src app.py
```

单元测试全部使用注入的 fake fetcher、临时缓存或本地 fixture，不访问真实网络。Streamlit 首屏、部分来源失败、全失败和视图切换使用内置 `streamlit.testing.v1.AppTest` 覆盖。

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
- 引用图方向为“引用论文 -> 被引论文”，仅展示能够匹配到当前结果集论文 ID 的引用边。

## 已知限制

- 引用边取决于来源响应是否包含可匹配的 `reference`、`references` 或 `referenced_works` 字段；当前 UI 未提供 Semantic Scholar API Key 配置。
- 真实学术 API 的连通性、限流时序和大样本字段漂移仍需在具备网络条件时手动验证。
- 当前统计和图分析面向单次交互式检索，尚未加入正式实验数据规模基准。
- Markdown/CSV 导出和离线完整演示链路留待 Batch 12。
