# DOC_INDEX - A0 文档盘点初稿

**基线：** `f7feffe`（A00 `docs: establish A00 project constitution`）

**盘点时间：** 2026-12-14 12:04:41 +08:00（Asia/Shanghai）

**盘点范围：** 当前 Git 跟踪的 `.md`、`.txt`、`.csv` 文件，以及工作树内的未跟踪文件状态。未把 `.git/`、依赖目录、缓存、浏览器证据和构建产物计入文档集合。

**本文件性质：** A0 只读盘点初稿。以下清理动作全部是提案，A0 没有删除、移动、改名或合并任何既有文件。

## 1. 盘点口径

- 文件集合以 `git -c core.quotepath=false ls-files -- '*.md' '*.txt' '*.csv'` 为起点。
- 行数使用 PowerShell `Get-Content` 计数；空文件计 0 行。
- 最后修改日期使用工作树文件的本地 `LastWriteTime`，不是 Git 提交时间。A00 迁移或路径更新可能只触及文件而未必修改正文。
- “被谁引用”按受跟踪 Markdown 中的完整路径、相对路径或可唯一解析的文件名统计；同一文件同一区域只保留一次。索引自身不把表格中的自我链接算作业务引用。
- Markdown 链接单独解析，支持相对路径、URL 解码和 `#` 锚点剥离。
- 重叠判定先做字符 2/3/5/8-gram 相似度筛选，再结合章节职责、重复事实和引用内容作人工复核。数字不是精确复制率；标为“候选”的对仍需 A1 核实。

## 2. 文件数量与类型

| 类型 | 数量 | 说明 |
|---|---:|---|
| `.md` | 24 | 包含本文件；A0 前为 23 个 |
| `.txt` | 1 | `code/requirements.txt` |
| `.csv` | 0 | 当前没有受跟踪的 CSV 文件 |
| 合计 | 25 | 包含本文件；A0 前为 24 个 |

## 3. 全部文档清单

| 路径 | 行数 | 最后修改 | 职责、读者与更新时机 | 被谁引用 |
|---|---:|---|---|---|
| `AGENT.md` | 99 | 2026-12-14 | 唯一项目宪法、阶段门禁和写入边界；所有后续执行者先读；治理规则变更时更新 | `README.md:78`; `doc/CHANGELOG.md:5-7`; `doc/DEVELOPMENT_BATCH_PLAN.md:12,405`; `doc/DEVELOPMENT_WORKFLOW.md:5,11`; `doc/IMPLEMENTATION_PLAN.md:7`; `doc/PROJECT_STATUS.md:43-44,53-54,66,71,86`; `doc/RESUME_CHECKPOINT.md:17`; `doc/SKILL_EXECUTION_GUIDE.md:46`; `doc/WEB_REDESIGN_BATCH_PLAN.md:306` |
| `README.md` | 239 | 2026-12-14 | 项目入口、当前能力、启动和验证；首次访问者与开发者；产品入口或运行方式变化时更新 | `AGENT.md:13,26`; `doc/BATCH_STATUS.md:582`; `doc/DEVELOPMENT_BATCH_PLAN.md:94,349,381-382`; `doc/IMPLEMENTATION_PLAN.md:329`; `doc/PLAN.md:234`; `doc/PROJECT_STATUS.md:64`; `doc/WEB_REDESIGN_BATCH_PLAN.md:184,227,285-286` |
| `PRODUCT.md` | 44 | 2026-12-13 | 产品定义、目标用户、价值与非目标；产品/答辩读者；产品边界变化时更新 | `AGENT.md:13,26`; `README.md:79,235` |
| `DESIGN.md` | 402 | 2026-12-13 | React 工作台设计系统与实现状态；前端设计与验收者；交互、视觉或状态设计变化时更新 | `AGENT.md:13,26`; `README.md:80,236`; `doc/BATCH_STATUS.md:903`; `doc/WEB_REDESIGN_BATCH_PLAN.md:228,289` |
| `code/README.md` | 390 | 2026-12-14 | 代码目录、API、单端口运行、测试和限制；运行/维护代码的开发者和验收者；代码入口或接口变化时更新 | `README.md:237`; `doc/BATCH_STATUS.md:582`; `doc/DEVELOPMENT_BATCH_PLAN.md:94,349,381`; `doc/IMPLEMENTATION_PLAN.md:329`; `doc/PROJECT_STATUS.md:64`; `doc/WEB_REDESIGN_BATCH_PLAN.md:184,227,286` |
| `code/requirements.txt` | 15 | 2026-12-12 | Python 运行与测试依赖；安装、运行和验收者；依赖契约变化时更新 | `README.md:92,109`; `code/README.md:67,109`; `doc/02_执行计划与实施流程.md:155`; `doc/BATCH_STATUS.md:464,625`; `doc/DEVELOPMENT_BATCH_PLAN.md:80,380`; `doc/FINAL_ACCEPTANCE.md:837`; `doc/IMPLEMENTATION_PLAN.md:330`; `doc/PLAN.md:28`; `doc/WEB_REDESIGN_BATCH_PLAN.md:183` |
| `doc/01_开题方案_简版.md` | 77 | 2026-12-13 | 开题方案简版、研究内容和预期成果；阶段 B 论文写作和答辩读者；论文立项内容变化时更新或迁入 `thesis/` | 无当前入链；属于论文输入源，当前未被其他 Markdown 明确引用 |
| `doc/02_执行计划与实施流程.md` | 163 | 2026-12-13 | 初始执行流程、技术要点、风险和交付物；历史计划读者；仅作历史参考，当前批次不以其为状态源 | 无当前入链；属于初始执行计划 |
| `doc/03_论文框架与参考文献方向.md` | 261 | 2026-12-13 | 论文章节框架和参考文献方向；阶段 B 论文写作读者；B0/B 阶段建立 `thesis/` 后更新或迁移 | 无当前入链；属于论文框架输入 |
| `doc/BATCH_STATUS.md` | 2236 | 2026-12-13 | Batch 1-32 的执行日志、命令和交接历史；审计和历史追溯读者；A1 前只作历史记录，不再承担当前状态 | `AGENT.md:61`; `README.md:85,232`; `doc/DEVELOPMENT_BATCH_PLAN.md:28,120,145,170,196,220,243,270,296,321,350,383,411`; `doc/DEVELOPMENT_WORKFLOW.md:100`; `doc/OPTIMIZATION_BATCH_PLAN_V2.md:205`; `doc/PROJECT_STATUS.md:74`; `doc/RESUME_CHECKPOINT.md:55`; `doc/WEB_REDESIGN_BATCH_PLAN.md:123,133,154,185,229,263,288,312` |
| `doc/CHANGELOG.md` | 8 | 2026-12-14 | 文档结构变更记录；治理和后续批次读者；文档删除、迁移或职责变化时更新 | `AGENT.md:60,62`; `README.md:230`; `doc/DEVELOPMENT_WORKFLOW.md:100`; `doc/PROJECT_STATUS.md:57,76`; `doc/RESUME_CHECKPOINT.md:54` |
| `doc/CODE_AUDIT.md` | 354 | 2026-12-13 | 代码结构、入口和历史冗余审计；代码审计与后续维护读者；批次审计结论变化时更新 | `README.md:234`; `doc/BATCH_STATUS.md:1474,1537,1547`; `doc/FINAL_ACCEPTANCE.md:817`; `doc/RESUME_CHECKPOINT.md:53` |
| `doc/DATA_MODEL_AND_INTERFACE_SPEC.md` | 219 | 2026-12-11 | 五类实体、核心接口和数据流约束；后端、前端和论文实现读者；数据模型或 API 契约变化时更新 | `doc/DEVELOPMENT_BATCH_PLAN.md:15`; `doc/IMPLEMENTATION_PLAN.md:9` |
| `doc/DEVELOPMENT_BATCH_PLAN.md` | 425 | 2026-12-14 | Batch 1-12 的历史实施计划；已完成批次的追溯读者；不再用于当前批次调度 | 无当前入链；仅在 A00 路径更新中触碰，正文仍是历史 Batch 1-12 |
| `doc/DEVELOPMENT_WORKFLOW.md` | 115 | 2026-12-14 | 当前阶段 A 的开发、验收、数据和文档工作流；当前执行者和调度员；工作流契约变化时更新 | `doc/CHANGELOG.md:6-7`; `doc/DEVELOPMENT_BATCH_PLAN.md:17`; `doc/IMPLEMENTATION_PLAN.md:11`; `doc/PROJECT_STATUS.md:53-54,86`; `doc/RESUME_CHECKPOINT.md:10` |
| `doc/FINAL_ACCEPTANCE.md` | 1038 | 2026-12-13 | Batch 32 及历史批次最终验收证据、命令、结果和边界；验收者、调度员和答辩读者；新的最终验收结论产生时更新 | `AGENT.md:13`; `README.md:53,87,233`; `doc/PROJECT_STATUS.md:16,63-64`; `doc/RESUME_CHECKPOINT.md:52`; `doc/WEB_REDESIGN_BATCH_PLAN.md:290,299` |
| `doc/IMPLEMENTATION_PLAN.md` | 376 | 2026-12-14 | 初始任务拆解和最低可交付方案，包含旧 Streamlit 任务；历史计划读者；不应直接作为当前实施顺序 | `doc/DEVELOPMENT_BATCH_PLAN.md:16` |
| `doc/OPTIMIZATION_BATCH_PLAN_V2.md` | 208 | 2026-12-13 | Batch 19-29 优化计划；历史 Batch 追溯和迁移读者；已被后续 Batch 30-32 及 A 阶段推进超越 | `doc/BATCH_STATUS.md:7` |
| `doc/PLAN.md` | 261 | 2026-12-13 | 毕业设计总体计划、研究定位、架构、评估和计划产出；论文/项目规划读者；可作为论文输入但不再作为运行计划 | `README.md:83,231`; `doc/DEVELOPMENT_BATCH_PLAN.md:14,16` |
| `doc/PROJECT_STATUS.md` | 92 | 2026-12-14 | 阶段 A 当前批次和状态的唯一事实源；所有人开始工作前读取；当前批次、风险或下一批变化时更新 | `AGENT.md:3,34,61`; `README.md:7,86,229`; `code/README.md:5`; `doc/DEVELOPMENT_BATCH_PLAN.md:13,384,405`; `doc/DEVELOPMENT_WORKFLOW.md:5,11,92`; `doc/IMPLEMENTATION_PLAN.md:8`; `doc/RESUME_CHECKPOINT.md:12,17,19,51`; `doc/WEB_REDESIGN_BATCH_PLAN.md:287,306` |
| `doc/RESUME_CHECKPOINT.md` | 55 | 2026-12-14 | 工作断点、恢复步骤、入口和证据入口；接手新对话的执行者；恢复路径变化时更新 | `doc/BATCH_STATUS.md:2022` |
| `doc/REVIEW_FINDINGS_2026-12-11.md` | 64 | 2026-12-11 | 2026-12-11 全项目复审的 P0/P1 问题记录；历史审计和回溯读者；原则上只归档 | `README.md:84` |
| `doc/SKILL_EXECUTION_GUIDE.md` | 46 | 2026-12-14 | B0 技能清单字段、任务类别、冒烟和回退规则；阶段 B 执行者；技能契约或 B0 方案变化时更新 | `doc/DEVELOPMENT_BATCH_PLAN.md:18`; `doc/IMPLEMENTATION_PLAN.md:10`; `doc/PROJECT_STATUS.md:55` |
| `doc/WEB_REDESIGN_BATCH_PLAN.md` | 315 | 2026-12-14 | Batch 13-18 Web 重构计划；历史 Web 重构追溯读者；计划已执行，当前不再作为调度事实源 | `README.md:83,231` |
| `doc/DOC_INDEX.md` | 224 | 2026-12-14 | 文档职责、读者、更新时机、引用、重叠和清理提案索引；调度员与 A1 执行者；每次文档结构盘点后更新 | `AGENT.md:39-40,62`; `doc/CHANGELOG.md:7`; `doc/PROJECT_STATUS.md:54,65,75,82,88,92`; `doc/RESUME_CHECKPOINT.md:11,18`。不计本文件表格中的自我生成引用 |

## 4. 引用关系与链接审计

### 4.1 Markdown 链接

扫描到 11 条相对文件链接，全部指向现存文件，失效 0 条：

| 来源 | 链接目标 | 结果 |
|---|---|---|
| `README.md` | `doc/PROJECT_STATUS.md`、`doc/CHANGELOG.md`、`doc/WEB_REDESIGN_BATCH_PLAN.md`、`doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`doc/CODE_AUDIT.md`、`PRODUCT.md`、`DESIGN.md`、`code/README.md` | 有效 |
| `code/README.md` | `../doc/PROJECT_STATUS.md` | 有效 |

### 4.2 指向不存在文件的普通路径引用

这些不是 Markdown 超链接，但属于“见 xxx.md”或反引号路径式引用。A1 应分别处理，不能把历史引用简单当成当前断链：

| 类别 | 位置与缺失路径 | 判定 |
|---|---|---|
| B0 阶段未来文件 | `AGENT.md:3,34,67,69,76`、`doc/PROJECT_STATUS.md:73`、`doc/SKILL_EXECUTION_GUIDE.md:7,11,29,46` 提到 `thesis/plan/STATE.md`、`thesis/plan/skills-inventory.md`、`thesis/refs/refs_verified.csv`、`thesis/data/evidence.csv` 等 | 计划和门禁明确说明由 B0 创建；当前不存在，不是当前文档断链 |
| 历史迁移文件 | `doc/CHANGELOG.md:6-7`、`doc/PROJECT_STATUS.md:44,53-54,66` 提到 `code/AGENT.md`、`doc/AGENT.md` | 已按 A00 记录删除；属于迁移历史，不应恢复 |
| 计划产出名 | `doc/PLAN.md:227-233` 提到 `01_项目介绍.md`、`02_开题报告.md`、`03_技术方案.md`、`04_数据模型与API设计.md`、`05_实验与评估方案.md`、`06_论文大纲.md`、`07_答辩问题预案.md` | 计划产出清单，当前文件不存在；需在论文阶段决定是否创建或改写成 `thesis/` 路径 |
| 可解析的裸文件名 | `README.md`、`code/README.md`、`doc/02_执行计划与实施流程.md`、`doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`doc/PLAN.md` 中的 `requirements.txt` | 可解析到 `code/requirements.txt`，不是断链 |
| 本文件 | `AGENT.md:39,40,62`、`doc/CHANGELOG.md:7`、`doc/PROJECT_STATUS.md:54,65,75,82,88,92`、`doc/RESUME_CHECKPOINT.md:11,18` 提到 `doc/DOC_INDEX.md` | A0 本文件创建后生效；A0 前为未来文件 |

未发现指向不存在文件的 Markdown `[]()` 链接。普通路径扫描的原始计数为 45 条候选，按上表分类后没有应归为“当前 Markdown 断链”的条目。

## 5. 内容重叠候选

严格字符相似度扫描没有发现任何文档对达到 60% 的 3-gram 余弦阈值；按文档职责、重复章节、重复命令和可迁移事实复核，以下文档对存在达到或超过约 60% 内容重叠的风险。表中“可疑度”是基于事实覆盖的人工判断，不是精确复制率。

| 文档对 | 可疑重叠 | 判定依据 | A1 建议 |
|---|---|---|---|
| `README.md` / `code/README.md` | 高 | 2-gram 余弦约 0.779；都复述当前能力、单端口入口、依赖安装、测试矩阵和已知限制 | 保留两个入口，但把易漂移数字和状态收口到 `PROJECT_STATUS`/`FINAL_ACCEPTANCE`，各自保留读者范围 |
| `doc/BATCH_STATUS.md` / `doc/FINAL_ACCEPTANCE.md` | 高 | 2-gram 余弦约 0.770，3-gram 约 0.569；同一批次的命令、通过数、证据和修复结论在多处重复 | 将当前验收事实保留在最终验收，历史命令按批次归档；先比对独有失败项和证据路径 |
| `doc/PLAN.md` / `doc/01_开题方案_简版.md` | 高 | 2-gram 余弦约 0.779；题目、研究问题、三源、统一模型、趋势/图谱/选题能力和交付目标基本同源 | 提案保留一份权威版本；独有开题措辞和预期成果先迁移再归档 |
| `doc/PLAN.md` / `doc/02_执行计划与实施流程.md` | 高 | 2-gram 余弦约 0.763，3-gram 约 0.519；目标、技术路线、模块、评估和交付物高度同题 | 只保留一份历史综合计划，执行流程中的独有风险/交付清单迁入索引或归档 |
| `doc/PLAN.md` / `doc/03_论文框架与参考文献方向.md` | 中高 | 同一项目定位、技术链和章节主题；2-gram 约 0.667，3-gram 约 0.436 | 论文框架以 `03`/未来 `thesis/` 为准，`PLAN` 只保留项目层面独有事实 |
| `README.md` / `doc/FINAL_ACCEPTANCE.md` | 中高 | 2-gram 约 0.768；README 复述 Batch 31/32 功能、视口矩阵、测试结果和运行入口 | README 改为能力摘要和证据入口，详细数字只留在验收记录 |
| `code/README.md` / `doc/BATCH_STATUS.md` | 中高 | 2-gram 约 0.753；API、测试结果、目录和已知限制被批量状态重复叙述 | 代码说明保留稳定契约，历史执行数字归档；不得让 README 复制当前批次状态 |
| `BATCH_STATUS.md` / `OPTIMIZATION_BATCH_PLAN_V2.md` | 中高 | 2-gram 约 0.717；共享 Batch 19-29 的批量标题、目标和验收命令 | 计划归档为历史，状态日志保留结果；迁移独有的“计划输入/约束” |
| `DEVELOPMENT_BATCH_PLAN.md` / `WEB_REDESIGN_BATCH_PLAN.md` | 中高，偏结构重复 | 2-gram 约 0.690，3-gram 约 0.533；共享 Batch 模板、执行流程和验收规则，但 Batch 范围和事实不同 | 两文件都按历史计划归档，不合并事实正文；保留各自 Batch 范围 |
| `PLAN.md` / `IMPLEMENTATION_PLAN.md` | 中高 | 目标、架构、任务拆解和交付范围同源；2-gram 约 0.586 | 先比对任务细节和旧 Streamlit 指令，再将历史实施计划归档 |
| `BATCH_STATUS.md` / `CODE_AUDIT.md` | 中高 | 2-gram 约 0.718；多个批次的审计结论、保留原因和验证命令重复出现 | 状态保留执行时间线，审计保留结构分类；交叉引用而不是双写结论 |

## 6. 超过两个批次未更新的计划类文档

基准为当前 Batch 32/A00，以下判断同时参考正文覆盖范围和最近实质提交；A00 对部分文件的路径触达不视为计划内容更新。

| 文档 | 当前覆盖范围 | 过期判断 | 处理方向 |
|---|---|---|---|
| `doc/DEVELOPMENT_BATCH_PLAN.md` | Batch 1-12 | 至少落后 20 个批次；Batch 1-12 已完成 | 归档；如仍有独有验收规则，先迁入工作流或历史索引 |
| `doc/WEB_REDESIGN_BATCH_PLAN.md` | Batch 13-18 | 至少落后 14 个批次；Batch 13-18 已完成 | 归档；保留 Web 重构的历史约束和设计来源 |
| `doc/OPTIMIZATION_BATCH_PLAN_V2.md` | Batch 19-29 | 落后 Batch 30-32 三个批次；计划范围已结束 | 归档；Batch 30-32 的验收信息已在最终验收/状态中追踪 |
| `doc/IMPLEMENTATION_PLAN.md` | 初始任务 1-10 | 没有当前批次号；任务 9 仍写 Streamlit，已被 React + FastAPI 工作台超越 | 归档或改写为历史输入，不能用于调度 |
| `doc/PLAN.md` | 初始总体计划 | 章节停在初始研究与实施设计，最近实质路径更新在 Batch 29；当前已进入 A0 | 作为论文输入保留候选；运行调度事实迁出并归档 |
| `doc/02_执行计划与实施流程.md` | 初始阶段 1-4 | 初始流程未覆盖 Batch 30-32、A00-A7 和 B0；属于历史执行计划 | 归档或并入论文计划附录，先迁移独有风险/交付物 |

`doc/01_开题方案_简版.md` 和 `doc/03_论文框架与参考文献方向.md` 是论文输入而非运行时计划，不按“批次过期”直接删除；它们应在 B0/B 阶段由 `thesis/` 接管，先迁移独有研究表述。

## 7. 同名文件与职责冲突

| 现象 | 文件或组 | 风险 | 边界判断 |
|---|---|---|---|
| 同名文件 | `README.md`、`code/README.md` | 项目入口与代码运行说明使用同名文件，读者可能误读范围和当前数字 | 保留两个文件；根 README 管产品和总入口，代码 README 管目录、API 和运行命令 |
| 多份计划 | `doc/PLAN.md`、`doc/02_执行计划与实施流程.md`、`doc/IMPLEMENTATION_PLAN.md`、`doc/DEVELOPMENT_BATCH_PLAN.md`、`doc/WEB_REDESIGN_BATCH_PLAN.md`、`doc/OPTIMIZATION_BATCH_PLAN_V2.md` | “初始计划”“实施计划”“批次计划”职责交叉，容易误把历史计划当当前任务 | A1 统一归档或合并；当前唯一状态仍为 `doc/PROJECT_STATUS.md` |
| 状态/验收双写 | `doc/PROJECT_STATUS.md`、`doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md` | 当前状态、历史执行和最终验收被交叉复述，测试数字可能漂移 | `PROJECT_STATUS` 只保留当前；`BATCH_STATUS` 保留历史；`FINAL_ACCEPTANCE` 保留可核查验收 |
| 审计/验收双写 | `doc/CODE_AUDIT.md`、`doc/FINAL_ACCEPTANCE.md` | 代码结构结论、修复说明和测试结果有重复段落 | 审计记录保留代码分类，最终验收记录保留行为结果 |
| Agent 同名历史 | `code/AGENT.md`、`doc/AGENT.md` 已删除；仅根 `AGENT.md` 保留 | 恢复子级 Agent 会重新产生规则漂移 | A0/A1 只保留历史迁移记录，不重新创建同名文件 |

当前扫描没有发现第二个实际存在的 `AGENT.md`；同名 `README.md` 是唯一根目录与子目录同基名文件对。

## 8. 清理提案表

**状态：** 仅提案。A0 没有执行任何保留、合并、归档或删除动作。A1 必须先比对独有事实，再改链接和更新 `doc/CHANGELOG.md`。

| 路径或范围 | 提案 | 理由 | 风险 | 是否需要迁移独有事实 |
|---|---|---|---|---|
| `AGENT.md`、`README.md`、`PRODUCT.md`、`DESIGN.md`、`code/README.md`、`code/requirements.txt` | 保留 | 分别承担规则、入口、产品、设计、代码说明和依赖契约 | 低；不能把状态数字继续复制到 README | 否，但 README 的易漂移事实应收口 |
| `doc/PROJECT_STATUS.md` 及其他当前状态来源 | 保留 `PROJECT_STATUS`，其余只引用 | 保持阶段 A 单一当前状态源 | 若其他文档复述数字，会产生漂移 | 是；先核对并迁移当前数字 |
| `doc/DEVELOPMENT_WORKFLOW.md`、`doc/DATA_MODEL_AND_INTERFACE_SPEC.md`、`doc/SKILL_EXECUTION_GUIDE.md` | 保留 | 分别是当前工作流、数据契约和 B0 技能契约 | 规则变更未同步会误导执行 | 否 |
| `doc/FINAL_ACCEPTANCE.md`、`doc/CODE_AUDIT.md` | 保留，建立交叉引用 | 验收结果和代码审计不可从短期状态中丢失 | 与 BATCH_STATUS 重复，需保持职责边界 | 是；把历史状态独有内容定位到最终验收或归档 |
| `doc/BATCH_STATUS.md` | 合并后归档候选 | 当前是完整的 Batch 历史时间线，但包含重复验收摘要 | 直接删除会丢失失败、修复和提交历史 | 是；先比对每批独有失败/限制，再归档 |
| `doc/DEVELOPMENT_BATCH_PLAN.md`、`doc/WEB_REDESIGN_BATCH_PLAN.md` | 归档 | Batch 1-18 已执行，当前无调度职责 | 可能含后来的设计约束和验收规则 | 是；迁移独有约束后再归档 |
| `doc/OPTIMIZATION_BATCH_PLAN_V2.md` | 归档 | Batch 19-29 已结束，当前已到 Batch 32/A0 | 独有 Batch 19-29 验收口径可能未进入最终验收 | 是；先比对命令、限制和三源决策 |
| `doc/IMPLEMENTATION_PLAN.md` | 归档或合并候选 | 初始任务拆解和 Streamlit 任务已被后续实现超越 | 旧技术栈被误执行，且可能丢失历史设计理由 | 是；只保留历史理由，不保留过期指令 |
| `doc/PLAN.md`、`doc/02_执行计划与实施流程.md` | 合并或归档候选 | 与论文/项目计划重叠，且处于初始规划阶段 | 删除会丢失研究定位、评估和交付约定 | 是；先区分论文事实与运行时计划 |
| `doc/01_开题方案_简版.md`、`doc/03_论文框架与参考文献方向.md` | 保留至 B0，再迁移 | 是论文开题和章节框架的直接输入，当前不是代码文档 | 过早归档会让 B0 缺少论文输入 | 是；B0 建立 `thesis/` 时迁入并记录来源 |
| `doc/REVIEW_FINDINGS_2026-12-11.md` | 归档 | 历史复审记录，不应与当前验收混淆 | 仍有价值的历史 P0/P1 证据 | 是；确认每个问题已在最终验收/审计中追踪 |
| 临时截图、旧导出、重复文档 | 本次提案删除，但当前集合中没有符合条件的新文件 | 避免把历史验收证据或论文输入误删 | 高；当前磁盘证据和最终交付可能有复现价值 | 本批不执行；A1 另行逐项核对 |

**删除提案数量：** 当前受跟踪 `.md`/`.txt`/`.csv` 集合中为 0。此前存在的 `code/AGENT.md`、`doc/AGENT.md` 已在 A00 按迁移记录删除，本索引不恢复、不重复删除。

## 9. A0 基线与扫描命令

### 9.1 修改前基线

基线提交为 `f7feffe`，工作树为干净状态，分支为 `main...origin/main [ahead 8]`。

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 26.39 s（pytest 自报 25.80 s） |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `npm test` | 69 passed，0 failed，0 cancelled | 1.55 s（Node 自报 1.24 s） |
| `npm run typecheck` | exit 0 | 0.48 s |
| `npm run build` | exit 0，2907 modules transformed | 0.98 s |
| `git diff --check` | exit 0，仅有既有 `.gitkeep` LF/CRLF 提示 | 未单独计时 |
| 构建后 `git status --short --branch` | 无额外跟踪文件变化，仅剩余分支行 | 未单独计时 |

### 9.2 写入后复验

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 26.58 s（pytest 自报 25.95 s） |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `npm test` | 69 passed，0 failed，0 cancelled | 1.60 s（Node 自报 1.29 s） |
| `npm run typecheck` | exit 0 | 0.55 s |
| `npm run build` | exit 0，2907 modules transformed | 0.99 s |
| 构建后 `git status --short --branch` | 仅 `?? doc/DOC_INDEX.md`，构建未改变已跟踪文件 | 未单独计时 |
| 文件集合与行数比对 | 实际 25，索引列出 25，缺失 0，多余 0 | 未单独计时 |
| Markdown 链接扫描 | 11 条，失效 0 | 未单独计时 |

### 9.3 扫描命令

```powershell
# 文件集合、行数和 mtime
git -c core.quotepath=false ls-files -- '*.md' '*.txt' '*.csv'
$files = @(git -c core.quotepath=false ls-files -- '*.md' '*.txt' '*.csv')
foreach ($f in ($files | Sort-Object)) {
    $item = Get-Item -LiteralPath $f
    $lines = if ($item.Length -gt 0) { (Get-Content -LiteralPath $f).Count } else { 0 }
    '{0}`t{1}`t{2:yyyy-MM-dd HH:mm:ss}' -f $f, $lines, $item.LastWriteTime
}

# Markdown 标题和普通路径候选
rg -n '^#{1,6} ' --glob '*.md' .
rg -n --hidden --glob '!code/frontend/node_modules/**' --glob '!code/web/static/dist/**' \
  '\.(md|txt|csv)|见 |详见|参见' AGENT.md README.md PRODUCT.md DESIGN.md code/README.md doc
```

另使用 PowerShell 输入管道的 Python 只读扫描脚本完成：

- Markdown `[]()` 相对链接解析、URL 解码、锚点剥离和存在性检查；
- 普通 `.md/.txt/.csv` 路径候选解析；
- 2/3/5/8-gram 字符余弦和精确 n-gram 覆盖；
- 按空行分段的内容重叠初筛；
- 排除 `.git/`、依赖目录、缓存和构建产物。

扫描时间为 2026-12-14 12:04:41 +08:00；A0 写入本文件后需再执行一次集合一致性复核。

## 10. 未覆盖边界

- 没有审查 `code/` 源码、业务逻辑或测试实现；本索引只处理文档结构和引用。
- 没有把 `.git/` 对象、`code/frontend/node_modules/`、Python/Node 缓存、`code/web/static/dist/` 构建产物或浏览器证据目录当作文档集合。
- 没有验证 `thesis/` 路径，因为 B0 尚未创建；相关路径按门禁标为未来引用。
- “重叠”是结构和词汇辅助判断，不是逐段事实合并结论；A1 必须阅读候选中的独有段落再决定归档或合并。
- 文件最后修改时间来自本地工作树 mtime；它可能受 checkout、迁移和编辑器触碰影响，不能单独证明正文实质修改。
- 没有执行清理、链接修复、状态文件更新、`CHANGELOG` 更新、A1 或 push。

## 11. 交接块

**完成项：** A0 已完成受跟踪文档集合盘点、行数和 mtime 记录、引用/链接扫描、重叠候选标记、过期计划和职责冲突识别，并形成保留/合并/归档/删除提案；完整修改前基线已通过。

**未完成项：** 未执行任何合并、归档、删除、链接修复或状态文件更新；`doc/PROJECT_STATUS.md` 未修改。A1 的最终索引、状态合并和文档迁移尚未开始。

**风险：** 多份计划、状态和验收文档仍存在重复事实；`doc/RESUME_CHECKPOINT.md:19` 的“写入状态文件”提示与本次 A0 只允许新增 `DOC_INDEX.md` 的边界冲突，必须由后续批次处理。普通路径中的未来 B0 文件和计划产出名不是当前 Markdown 断链，但不能被误认为已经存在。

**下一批前提：** 调度员确认本 A0 提交和工作树干净后，才能启动 A1；A1 必须先核对独有事实、决定 `thesis/` 迁移和归档顺序，再修改状态、链接和文档结构。
