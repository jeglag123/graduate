# 多源学术 API 文献趋势分析与选题辅助平台

## 当前状态

当前已完成 Batch 1：Python 工程骨架与统一数据模型。已有：

1. 统一目录约定；
2. 开发标准；
3. 可安装的依赖清单；
4. `Paper / Author / Venue / Keyword / Citation` 五类实体模型；
5. 模型 JSON 序列化与反序列化测试。

API 采集、缓存、归一化、去重、分析、Streamlit 界面和导出功能将在后续 Batch 中实现。

## 目标技术栈

| 层次 | 技术 |
|---|---|
| 界面 | Streamlit |
| 数据处理 | pandas |
| 图分析 | NetworkX |
| 可视化 | Plotly |
| 存储 | SQLite / Parquet |
| 请求 | requests / httpx |
| 测试 | pytest |

## 计划目录结构

```text
code/
├── app.py
├── requirements.txt
├── config/
├── src/
│   ├── apis/
│   ├── models/
│   ├── processing/
│   ├── analysis/
│   ├── visualization/
│   └── utils/
└── tests/
```

## 开始开发

1. 先读根目录 `AGENT.md`；
2. 再读 `doc/AGENT.md`；
3. 再读 `code/AGENT.md`；
4. 最后读 `doc/IMPLEMENTATION_PLAN.md`；
Batch 1 已完成；后续开发必须严格按 `doc/DEVELOPMENT_BATCH_PLAN.md` 执行。

## 安装与测试

```powershell
cd code
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m pytest
```

当前单元测试只验证本地模型行为，不访问真实网络。

## 统一模型

五类模型都提供 `to_dict()` 与 `from_dict()`：

| 模型 | 用途 |
|---|---|
| `Paper` | 统一表示四个学术 API 返回的论文记录 |
| `Author` | 表示作者及保守对齐所需字段 |
| `Venue` | 表示期刊或会议 |
| `Keyword` | 表示关键词、关联论文和年度频次 |
| `Citation` | 表示论文之间的有向引用关系 |

`Paper` 的可选字段允许为 `None`，`authors`、`keywords`、`source` 默认为空列表，`citation_count` 默认为 0，`raw` 保留原始 API 数据用于追溯。

## 运行要求

项目完成后应支持：

```bash
streamlit run app.py
pytest
```

当前 Batch 1 尚无 Streamlit 入口；`app.py` 将在后续界面批次中创建。
