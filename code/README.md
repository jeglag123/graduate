# 多源学术 API 文献趋势分析与选题辅助平台

## 当前状态

当前目录处于“开发准备完成，代码尚未开始实现”的阶段。已有：

1. 统一目录约定；
2. 开发标准；
3. 实施计划；
4. 测试要求；
5. 前端质量标准。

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
5. 从任务 1 开始实现。

## 运行要求

项目完成后应支持：

```bash
streamlit run app.py
pytest
```

当前尚无可运行代码，以上为最终目标。
