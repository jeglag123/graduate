# 文档索引

本文件只说明文档职责、读者、更新时机和归档入口，不保存当前批次、测试数字或验收结论。当前状态读取 [项目当前状态](PROJECT_STATUS.md)。

## 1. 阶段 A 活动执行文档

当前阶段 A 活动执行文档固定为以下 7 份。

| 文档 | 职责 | 读者 | 更新时机 |
|---|---|---|---|
| [code/README.md](../code/README.md) | 代码目录、运行入口、实体/API/数据流契约、模块边界、测试命令和限制 | 开发者、验收者、维护者 | 代码入口、接口、数据契约或运行方式变化 |
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | 阶段 A 当前批次、基线、冲突、迁移映射、恢复顺序和交接块 | 调度员、当前批次执行者 | 每批开始、完成、失败或交接 |
| [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md) | 当前产品最终验收事实、任务号、视口矩阵、命令和证据边界 | 验收者、答辩读者 | 当前最终验收结论变化 |
| [DEVELOPMENT_WORKFLOW.md](DEVELOPMENT_WORKFLOW.md) | 批次执行、代码质量、数据证据、前端验收和完成判据 | 阶段 A 执行者 | 工作流契约变化 |
| [DOC_INDEX.md](DOC_INDEX.md) | 活动文档和归档目录的职责索引 | 所有后续执行者 | 文档新增、移动、合并或删除 |
| [CHANGELOG.md](CHANGELOG.md) | 文档结构变更、迁移目标和删除原因 | 审计者、后续维护者 | 每次文档结构变化 |
| [SKILL_EXECUTION_GUIDE.md](SKILL_EXECUTION_GUIDE.md) | B0 技能清单字段、冒烟和回退规则 | B0 执行者 | 技能执行契约变化 |

以上 7 份执行文档（已含 `code/README.md`）、根目录 4 份治理/产品文档和下方 3 份用户交付文档组成 14 份活动 Markdown 白名单。`doc/archive/` 不属于活动白名单，只用于历史追溯；任何恢复、答辩或当前验收都不得从归档正文读取当前状态。

## 2. 用户交付文档

| 文档 | 职责 | 读者 | 更新时机 |
|---|---|---|---|
| [USER_GUIDE.md](USER_GUIDE.md) | 启动、检索、六视图、论文、BibTeX、GB/T、待办、导出、移动端和错误恢复操作手册 | 使用者、答辩者、验收者 | 界面操作或错误恢复路径变化 |
| [MOBILE_ACCESS.md](MOBILE_ACCESS.md) | `-Lan`、二维码、同网段手机步骤、防火墙、专用网络、代理、端口排查和临时隧道边界 | 手机演示者、答辩者、维护者 | 手机入口或网络排错路径变化 |
| [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | 5 分钟答辩演示的时间、点击路径、可见结果和离线备用路径 | 答辩者、演示者 | 主演示流程或关键界面变化 |
| [assets/user-guide/](assets/user-guide/) | 用户手册固定截图资产；只允许使用 A3/A4 正式 8000 验收截图并做裁剪或缩放 | 文档维护者 | 对应界面验收证据更新 |

## 3. 根目录治理与产品文档

| 文档 | 职责 | 读者 | 更新时机 |
|---|---|---|---|
| [AGENT.md](../AGENT.md) | 唯一项目宪法、阶段门禁、事实优先级和写入边界 | 所有执行者 | 治理规则经确认变化 |
| [README.md](../README.md) | 产品入口、快速启动、技术架构和总导航 | 首次访问者、答辩读者 | 产品定位或总入口变化 |
| [PRODUCT.md](../PRODUCT.md) | 产品目标、用户、价值、功能边界和非目标 | 产品与答辩读者 | 产品边界变化 |
| [DESIGN.md](../DESIGN.md) | 视觉系统、交互规范和实现状态 | 前端设计与验收者 | 设计系统变化 |

`code/requirements.txt` 是 Python 依赖契约，不是说明文档；依赖变化时同步更新 [code/README.md](../code/README.md)。

## 4. 归档目录

| 目录 | 内容 | 使用方式 |
|---|---|---|
| [archive/plans/](archive/plans/) | `02_执行计划与实施流程`、Batch 1-12、初始实施计划、Batch 19-29、总体计划和 Web 重构计划 | 只用于追溯已执行决策和计划理由 |
| [archive/history/](archive/history/) | Batch 1-32 执行时间线、提交哈希、失败记录、任务号、截图路径和早期最终验收正文 | 只用于历史审计，不承担当前状态 |
| [archive/reviews/](archive/reviews/) | 2026-12-11 全项目复审的 P0/P1 发现和修复归属 | 追溯审查问题及其后续批次 |
| [archive/design/](archive/design/) | 早期数据模型与接口规范 | 对照当前契约演进 |
| [archive/thesis-input/](archive/thesis-input/) | 开题简版和论文七章框架、参考文献方向 | B0 建立 `thesis/` 时读取，不由 A1 迁入 |
| [archive/audit/](archive/audit/) | 历史代码结构、legacy 分类、性能入口和冗余审计 | 追溯长期维护边界 |

## 5. 阅读路径

- 接手阶段 A：`AGENT.md` → `PROJECT_STATUS.md` → 当前任务卡 → `DEVELOPMENT_WORKFLOW.md`。
- 修改代码：增加 `code/README.md`，核对实体、API、数据流、legacy 边界和测试命令。
- 验收产品：`FINAL_ACCEPTANCE.md` → `code/README.md` → 最新证据目录。
- 使用产品：`README.md` → `USER_GUIDE.md`；手机演示加读 `MOBILE_ACCESS.md`，现场答辩再读 `DEMO_SCRIPT.md`。
- 启动 B0：`SKILL_EXECUTION_GUIDE.md` → `archive/thesis-input/01_开题方案_简版.md` → `archive/thesis-input/03_论文框架与参考文献方向.md`；B0 再建立 `thesis/`。
- 追查历史：从 `archive/history/BATCH_STATUS.md` 的批次或提交哈希进入对应记录，再查同批计划和截图路径。

## 6. 维护规则

1. 当前状态只写 `PROJECT_STATUS.md`，当前最终验收只写 `FINAL_ACCEPTANCE.md`。
2. 代码稳定契约只写 `code/README.md`，历史实现理由留在归档。
3. 已执行计划优先归档，不直接改写为当前任务。
4. 移动、合并或删除文档前，先确认独有事实已有幸存落点，再更新本索引和 `CHANGELOG.md`。
5. 归档正文保持原样；只允许修正因移动产生的失效路径和增加明确的归档说明。
