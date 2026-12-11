# 多源学术 API 文献趋势分析与选题辅助平台

## 项目定位

本项目要做一个基于 Crossref、OpenAlex、Semantic Scholar、arXiv 等开放学术 API 的文献趋势分析与选题辅助平台。系统目标是把分散的论文、作者、期刊、关键词和引用关系统一建模，再输出：

1. 年度论文趋势；
2. 热门关键词；
3. 关键词共现图；
4. 引用网络；
5. 核心论文；
6. 可解释的选题建议。

## 目录结构

```text
云端api选题/
├── AGENT.md
├── README.md
├── doc/
│   ├── AGENT.md
│   ├── PLAN.md
│   ├── IMPLEMENTATION_PLAN.md
│   ├── DATA_MODEL_AND_INTERFACE_SPEC.md
│   ├── SKILL_EXECUTION_GUIDE.md
│   ├── DEVELOPMENT_WORKFLOW.md
│   ├── 01_开题方案_简版.md
│   ├── 02_执行计划与实施流程.md
│   └── 03_论文框架与参考文献方向.md
├── code/
│   ├── AGENT.md
│   ├── README.md
│   ├── requirements.txt
│   ├── app.py
│   ├── src/
│   └── tests/
└── 文档/
```

## 交接说明

如果你要在另一个分支里执行开发，请按以下顺序读：

1. `AGENT.md`
2. `doc/AGENT.md`
3. `code/AGENT.md`
4. `doc/DATA_MODEL_AND_INTERFACE_SPEC.md`
5. `doc/SKILL_EXECUTION_GUIDE.md`
6. `doc/DEVELOPMENT_WORKFLOW.md`
7. `doc/IMPLEMENTATION_PLAN.md`

然后从 `doc/IMPLEMENTATION_PLAN.md` 的任务 1 开始实施。

## 当前状态

- Batch 1-12 已完成
- 四源学术 API 检索、统一建模、去重和分析已实现
- Streamlit 工作台、图表、选题线索和报告导出已实现
- Markdown 与 CSV 导出支持离线端到端复现
- 本地测试、编译、health smoke 和双子 Reviewer 已完成
- Git 仓库与 GitHub 远端已配置；本批不执行 push

## 开发批次

详细执行顺序和验收标准见：

- [`doc/DEVELOPMENT_BATCH_PLAN.md`](doc/DEVELOPMENT_BATCH_PLAN.md)
- [`doc/BATCH_STATUS.md`](doc/BATCH_STATUS.md)

项目按 Batch 1 至 Batch 12 顺序推进，每个 Batch 使用独立开发对话、独立提交和完整验证。

## 使用入口

要求 Python 3.11+。

```powershell
cd code
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

常用验证：

```powershell
cd code
python -m pytest
python -m compileall src app.py
```

研究方向演示入口：

1. `software testing`
2. `microservice reliability`
3. `cloud native security`

Batch 12 已提供本地 fixture 离线端到端复现命令，详见 [`code/README.md`](code/README.md)。

## 代码仓库

- GitHub: <https://github.com/jeglag123/graduate>
- 默认分支: `main`
