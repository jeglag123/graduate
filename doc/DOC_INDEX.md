# 文档索引

本文件只说明活动文档职责、读者、更新时机和归档入口，不保存当前批次、测试数字或验收结论。当前状态读取 [PROJECT_STATUS.md](PROJECT_STATUS.md)。

## 1. 活动文档

当前活动 Markdown 固定为以下 10 份。

| 文档 | 一句话职责 | 读者 | 更新时机 |
|---|---|---|---|
| [AGENT.md](../AGENT.md) | 唯一项目宪法：事实优先级、阶段门禁、基线、文档、论文和交接规则。 | 所有执行者 | 治理或工作流契约变化 |
| [README.md](../README.md) | 产品定位、受众、成功标准、能力、快速启动、边界和总导航。 | 首次访问者、答辩读者 | 产品定位或正式入口变化 |
| [DESIGN.md](../DESIGN.md) | 视觉、状态、响应式、组件、可访问性和 Web-only 设计边界。 | 前端设计者、验收者 | 视觉或交互规范变化 |
| [code/README.md](../code/README.md) | 代码目录、运行、API、数据契约、模块边界、测试和限制。 | 开发者、验收者、维护者 | 代码入口、接口或数据契约变化 |
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | 阶段 A 当前批次、基线、限制、B01 门禁和交接。 | 调度员、当前执行者 | 每批开始与收口 |
| [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md) | 当前 Web-only 最终验收事实、任务号、证据和限制。 | 验收者、答辩读者 | 最终验收结论变化 |
| [USER_GUIDE.md](USER_GUIDE.md) | 启动、六视图、论文、引用、待办、导出、窄窗口和错误恢复。 | 使用者、答辩者、验收者 | 界面操作或恢复路径变化 |
| [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | 5 分钟答辩的时间、点击路径、可见结果和离线备用。 | 答辩者、演示者 | 主演示流程变化 |
| [DOC_INDEX.md](DOC_INDEX.md) | 活动文档职责、读者、更新时机和归档目录。 | 所有后续执行者 | 文档新增、移动、合并或删除 |
| [CHANGELOG.md](CHANGELOG.md) | 文档移动、合并、删除、事实迁移和结构原因。 | 审计者、后续维护者 | 每次文档结构变化 |

`doc/archive/` 不属于活动白名单，只用于历史追溯。恢复、答辩和当前验收不得从归档正文读取当前状态。

## 2. 归档目录

| 目录 | 内容 | 使用方式 |
|---|---|---|
| [archive/history/](archive/history/) | Batch 1-32、A5-A8 状态、A6-A8 验收、旧产品定义、旧工作流、旧技能指南和已下线移动入口。 | 追溯历史结论、任务号和迁移原因 |
| [archive/plans/](archive/plans/) | 初始实施计划、Batch 1-12、Web 重构、Batch 19-29 和总体计划。 | 追溯已执行决策 |
| [archive/reviews/](archive/reviews/) | 2026-12-11 全项目复审问题和修复归属。 | 追溯审查问题 |
| [archive/design/](archive/design/) | A8 设计全文和早期数据模型与接口规范。 | 对照规范演进 |
| [archive/audit/](archive/audit/) | 历史代码审计和 A8 代码说明全文。 | 追溯维护边界 |
| [archive/thesis-input/](archive/thesis-input/) | 开题简版、论文框架和参考文献方向。 | B01 获准后作为输入 |

## 3. 阅读路径

- 接手阶段 A：`AGENT.md` -> `PROJECT_STATUS.md` -> 当前任务卡。
- 修改代码：增加 `code/README.md`，核对 API、数据流、模块边界和测试命令。
- 验收产品：`FINAL_ACCEPTANCE.md` -> 最新证据目录。
- 使用产品：`README.md` -> `USER_GUIDE.md`；现场演示再读 `DEMO_SCRIPT.md`。
- 阶段 B：`thesis/plan/STATE.md` -> `thesis/plan/skills-inventory.md` -> `archive/thesis-input/`。
- 追查历史：从 `archive/history/BATCH_STATUS.md` 的批次或 SHA 进入。

## 4. 维护规则

1. 当前状态只写 `PROJECT_STATUS.md`。
2. 最终验收只写 `FINAL_ACCEPTANCE.md`。
3. 代码稳定契约只写 `code/README.md`。
4. 已执行计划移入归档，不直接改写为当前任务。
5. 移动、合并或删除前确认独有事实已有落点，并更新本文件和 `CHANGELOG.md`。
6. 活动文档本地链接必须为零失效；归档只修机械路径。
