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
│   └── README.md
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

- 规划完成
- 目录约定完成
- 数据模型规范完成
- 技能执行指南完成
- 开发流程完成
- 开发 Batch 计划完成
- Git 仓库与 GitHub 远端已配置
- 代码尚未开始实现

## 开发批次

详细执行顺序和验收标准见：

- [`doc/DEVELOPMENT_BATCH_PLAN.md`](doc/DEVELOPMENT_BATCH_PLAN.md)
- [`doc/BATCH_STATUS.md`](doc/BATCH_STATUS.md)

项目按 Batch 1 至 Batch 12 顺序推进，每个 Batch 使用独立开发对话、独立提交和完整验证。

## 代码仓库

- GitHub: <https://github.com/jeglag123/graduate>
- 默认分支: `main`
