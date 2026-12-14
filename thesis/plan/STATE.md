# 论文阶段状态

**阶段：** B - 论文、证据与交付

**当前批次：** B0 论文工作区骨架与能力盘点

**状态：** 完成；等待调度员人工确认后进入下一批

**阶段 A 基线：** `4994451 chore: complete A7 stage A acceptance`

**更新时间：** 2026-12-14

## 1. 阶段 B 状态

- B0 只建立论文工作区、论文阶段状态、宿主技能清单、只读结构校验器和构建说明。
- 本批没有启动 B01，没有创建章节正文、参考文献数据、证据数据或正式图表。
- 论文进度以本文件为唯一状态源；阶段 A 的产品状态仍以 `doc/PROJECT_STATUS.md` 为唯一状态源。
- 每次阶段 B 批次开始前，必须重新读取本文件、`thesis/plan/skills-inventory.md` 和对应任务卡。

## 2. 基线事实引用

- 阶段 A 总验收与正式入口、任务号、浏览器矩阵和边界：`doc/FINAL_ACCEPTANCE.md`。
- 阶段 A 收尾状态和 A7 交接块：`doc/PROJECT_STATUS.md`。
- B0 技能字段、冒烟与回退规则：`doc/SKILL_EXECUTION_GUIDE.md`。
- 论文题目、研究内容和七章框架：`doc/archive/thesis-input/01_开题方案_简版.md`、`doc/archive/thesis-input/03_论文框架与参考文献方向.md`。
- 活动数据源固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 不在当前阶段 B 检索与写作链路中恢复。

## 3. 允许目录与写入边界

- 阶段 B 只允许写 `thesis/`。
- B0 允许写入 `thesis/plan/`、`thesis/tools/`、`thesis/README-build.md` 以及空工作目录占位文件。
- 不得修改 `code/`、`doc/`、根 `AGENT.md`、根 `README.md` 或 `doc/archive/`。
- 不得在 `thesis/` 下新建第二份 `AGENT.md`。
- 临时冒烟产物只能位于被 Git 忽略的 `thesis/.tmp/`，批次结束前删除。

## 4. 暂停门禁

- B0 完成后暂停，不自动创建 B01，不写任何章节或图表正文。
- B01 只有在人工确认 B0 已提交、工作树干净且技能/环境回退可接受后才能启动。
- 参考文献、证据和正文任务开始前必须重新读取 `thesis/plan/skills-inventory.md`，不能把本批技能名当作永久契约。
- 阶段 B 任一后续批次不得修改 `code/`；发现产品事实冲突时记录到当前批次交接块，不静默改写。

## 5. B0 校验约定

- 校验命令：`python thesis/tools/verify.py`
- 退出码 `0`：全部结构与数据已就绪。
- 退出码 `2`：B0 骨架有效，但 `refs_verified.csv`、`evidence.csv` 或正文等后续文件尚未就绪。
- 退出码 `1`：目录、状态、技能清单、表头、禁用词、引用 key 或证据标记存在错误。
- B0 的预期结果是退出码 `2`，不得把“后续文件未就绪”表述成全部通过。
- 2026-12-14 实测：`OK=22`、`PENDING=3`、`ERROR=0`，PowerShell `$LASTEXITCODE=2`；三个 PENDING 分别是参考文献表、证据表和正文尚未创建。

## 6. 交接块

完成项：B0 目录骨架、阶段状态、实际宿主技能盘点与冒烟、环境探测、只读校验器、构建说明、预期 `verify.py` 结果和本地 Git 提交。

未完成项：B01 尚未启动；`refs_verified.csv`、`evidence.csv`、正文、正式图表、Word 构建入口和最终论文均未创建。

风险：OpenAlex 2026-12-14 冒烟返回 429；生成式概念图缺少 `OPENROUTER_API_KEY`；Mermaid CLI、Graphviz、Pandoc 和 LibreOffice 当前不在 `PATH`；NetworkX 与科学可视化技能的示例版本高于本机运行版本，复杂 API 仍需在首次实际使用时复核。

下一批前提：B0 本地提交完成、提交后工作树干净、调度员人工确认可以启动 B01；B01 必须从真实文献检索和 `refs_verified.csv` 建表开始，不得直接写无来源正文。
