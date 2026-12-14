# 项目当前状态

**更新时间：** 2026-12-14

**当前阶段：** 阶段 A - 项目收尾

**当前批次：** A2 方向待办 schema v2、状态与交互重构

**基线提交：** `d595e6e docs: consolidate A1 documentation set`

**当前产品基线：** Batch 32 + A2 方向待办升级；后端 API 基线仍为 `dde8c2d fix: close Batch 32 final review findings`

## 0. A2 当前任务与改前基线

A2 只升级方向待办的数据、筛选、状态、撤销、失效判定和可访问性，不改变方向推荐、相关论文排序、检索、报告导出等 A2 外功能。

2026-12-14 在干净工作树 `d595e6e` 上执行，分支为 `main...origin/main [ahead 10]`：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 28.25 s |
| `npm test` | 69 passed，0 failed | 1.80 s |
| `npm run typecheck` | exit 0 | 0.65 s |
| `npm run build` | exit 0，2907 modules；构建后无额外跟踪改动 | 1.23 s |
| `python -m compileall src web app.py` | exit 0 | 0.12 s |
| `git diff --check` | exit 0，仅有 `.gitkeep` 既有 LF/CRLF 提示 | 0.09 s |

### A2 改后验证

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 26.74 s |
| `npm test` | 79 passed，0 failed | 1.70 s |
| `npm run typecheck` | exit 0 | 0.57 s |
| `npm run build` | exit 0，2915 modules；构建后无额外跟踪改动 | 1.14 s |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `git diff --check` | exit 0，仅 LF/CRLF 提示 | 0.09 s |

正式 `http://127.0.0.1:8000` demo 验收：

- A2 专项任务 `08c81e431e1840e085ea2e06819696ce`：10 组检查通过，3 张截图；搜索、状态、两种排序、键盘切换/Enter、删除撤销、Markdown、刷新恢复、离线回退、失效卡、清空确认、空态跳转、移动安全区、背景滚动锁、焦点循环和焦点恢复全部通过。
- A2 专项 390×844：`pageScrollWidth=390`，面板范围 `0–390px`，页面 console error 0；仅记录 2 条由故意失效 job `ffffffffffffffffffffffffffffffff` 触发的预期 404 资源日志。
- 既有 Batch 32 单端口回归任务 `bc44408538184f838064bb86143f7a53`：六档视口 × 六视图 36 项通过，7 张截图，console error 0。

## 1. A1 基线

在干净工作树 `2e2e475` 上执行。分支为 `main...origin/main [ahead 9]`。

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 29.09 s |
| `npm test` | 69 passed，0 failed | 1.83 s |
| `npm run typecheck` | exit 0 | 0.80 s |
| `npm run build` | exit 0，2907 modules；构建后无额外跟踪改动 | 1.39 s |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `git diff --check` | exit 0 | 0.09 s |

基线构建后 `git status --short --branch` 仅有 `## main...origin/main [ahead 9]`。

## 2. A1 改后验证

| 检查项 | 改后结果 | 结论 |
|---|---|---|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告，28.55 s | 与基线一致，未下降 |
| `npm test` | 69 passed，0 failed，1.65 s | 与基线一致，未下降 |
| `npm run typecheck` | exit 0，0.58 s | 通过 |
| `npm run build` | exit 0，2907 modules，0.98 s | 通过 |
| 构建前后状态 | 状态条目均为 24，差异 0 | 无额外跟踪文件变化 |
| `python -m compileall src web app.py` | exit 0，0.11 s | 通过 |
| `git diff --cached --check` | exit 0，0.09 s | 通过 |
| Markdown 相对链接扫描 | 24 份文档，56 条相对链接，失效 0 | 通过 |
| 普通路径引用扫描 | 697 条候选，当前失效 0 | 通过 |
| 非当前路径分类 | 未来 `thesis/` 11 条，历史迁移 29 条，外部证据 1 条 | 已区分 |
| 活动 Markdown 白名单 | 7 份全部存在，无额外活动执行文档 | 通过 |
| 历史文档归档 | 必需 12 份 + 验收历史拆分 1 份 | 全部位于 `doc/archive/` |
| `RESUME_CHECKPOINT.md` | 已删除 | 事实映射完整 |
| 内容级事实校验 | 7 份逐字未变，5 份仅路径替换；13 个任务号、66 个提交 token、7 个论文章节全部存活 | 失败 0 |

## 3. 当前交付状态

- React + FastAPI 单端口工作台是正式交付入口：`http://127.0.0.1:8000`。
- 活动检索来源固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 只保留旧结果只读兼容。
- A2 没有扩大真实 API 验收范围；正式 8000 demo 专项和既有 36 项浏览器矩阵已重跑，真实三源历史结果继续作为当前外部数据证据。
- 当前验收任务号、真实三源结果、六视口矩阵、截图证据和边界只写在 [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md)。
- 正式入口、代码模块、实体/API/数据流契约和测试命令见 [code/README.md](../code/README.md)。

## 4. A1 事实迁移映射

| 原文件 | 新位置或处理 | 独有事实的幸存落点 |
|---|---|---|
| `doc/01_开题方案_简版.md` | [archive/thesis-input/01_开题方案_简版.md](archive/thesis-input/01_开题方案_简版.md) | 题名、研究背景、研究内容、系统功能、技术路线和预期成果原样保留，B0 从归档读取 |
| `doc/02_执行计划与实施流程.md` | [archive/plans/02_执行计划与实施流程.md](archive/plans/02_执行计划与实施流程.md) | 初始流程、成功标准、风险应对和交付物原样保留；当前流程以 `DEVELOPMENT_WORKFLOW.md` 为准 |
| `doc/03_论文框架与参考文献方向.md` | [archive/thesis-input/03_论文框架与参考文献方向.md](archive/thesis-input/03_论文框架与参考文献方向.md) | 七章结构、实验设计、评价指标、不足与参考文献方向原样保留，B0 从归档读取 |
| `doc/BATCH_STATUS.md` | [archive/history/BATCH_STATUS.md](archive/history/BATCH_STATUS.md) | Batch 1-32 标题、提交哈希、测试数字、失败过程、任务号、截图路径和交接原样保留；当前状态改由本文件承担 |
| `doc/CODE_AUDIT.md` | [archive/audit/CODE_AUDIT.md](archive/audit/CODE_AUDIT.md)；长期有效事实并入 `code/README.md` | 生产、legacy、仅测试/验收分类、长文件保留原因和运行入口边界已写入代码说明；历史审计正文保留 |
| `doc/DATA_MODEL_AND_INTERFACE_SPEC.md` | [archive/design/DATA_MODEL_AND_INTERFACE_SPEC.md](archive/design/DATA_MODEL_AND_INTERFACE_SPEC.md)；当前契约并入 `code/README.md` | 五类实体、归一化、去重、分析、引用、API、公开窗口和数据流已按源码修订；旧规范正文保留 |
| `doc/DEVELOPMENT_BATCH_PLAN.md` | [archive/plans/DEVELOPMENT_BATCH_PLAN.md](archive/plans/DEVELOPMENT_BATCH_PLAN.md) | Batch 1-12 目标、执行顺序、Reviewer 和验收规则原样保留，不再承担当前调度 |
| `doc/IMPLEMENTATION_PLAN.md` | [archive/plans/IMPLEMENTATION_PLAN.md](archive/plans/IMPLEMENTATION_PLAN.md) | 初始任务 1-10、最低可交付版本和旧 Streamlit 路径原样保留，作为历史设计依据 |
| `doc/OPTIMIZATION_BATCH_PLAN_V2.md` | [archive/plans/OPTIMIZATION_BATCH_PLAN_V2.md](archive/plans/OPTIMIZATION_BATCH_PLAN_V2.md) | Batch 19-29 目标、约束和验收口径原样保留 |
| `doc/PLAN.md` | [archive/plans/PLAN.md](archive/plans/PLAN.md) | 总体定位、架构、评估方案、计划产出和假设原样保留，由 B0 按需读取 |
| `doc/REVIEW_FINDINGS_2026-12-11.md` | [archive/reviews/REVIEW_FINDINGS_2026-12-11.md](archive/reviews/REVIEW_FINDINGS_2026-12-11.md) | 复审基线 `45e0cb3`、P0/P1 问题、优点和修复归属原样保留 |
| `doc/WEB_REDESIGN_BATCH_PLAN.md` | [archive/plans/WEB_REDESIGN_BATCH_PLAN.md](archive/plans/WEB_REDESIGN_BATCH_PLAN.md) | Batch 13-18 Web 重构、视觉方向、技术约束和验收矩阵原样保留 |
| `doc/FINAL_ACCEPTANCE.md` | 活动文件压缩；Batch 18-31 正文移入 [archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md](archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md) | Batch 32 当前事实留在活动文件；早期任务号、失败过程、命令、截图和限制保留在历史文件 |
| `doc/RESUME_CHECKPOINT.md` | 删除，不归档 | 恢复顺序迁入本文件第 7 节；正式入口和验证命令迁入 `code/README.md`；证据入口由本文件和 `DOC_INDEX.md` 承担 |

归档正文保持原内容。除移动产生的路径修正和 `FINAL_ACCEPTANCE` 拆分说明外，不改写历史结论。

## 5. 事实冲突与处理

| 冲突或漂移 | 权威来源 | A1 处理 |
|---|---|---|
| `PROJECT_STATUS.md` 仍写 A00，现场 HEAD 已为 A0 `2e2e475` | Git 提交历史和现场扫描 | 当前批次改为 A1，记录 A0 已完成且未 push |
| `RESUME_CHECKPOINT.md` 仍提示启动 A0 | Git 历史、A0 提交 | 迁移恢复顺序后删除文件 |
| `code/README.md` 写 `pytest 575`、`npm test 64` 和 Batch 31 验收 | A1 现场测试 | 改写为 A1 现场 `577 passed`、`69 passed`，不再复制逐 Batch 能力史 |
| Batch 32 部分正文只列五档视口，但验收脚本和报告为六档 | `batch32-single-port-report.json` 的 36 条矩阵 | 活动验收统一记录六档：1440、1280、1160、1024、768、390 |
| 旧数据规范缺少 `suspected_author_ids`、`source_records`、公开窗口和退役来源约束 | `src/models/`、`web/schemas.py`、`web/serializers.py` | `code/README.md` 按当前源码合并，旧规范归档 |
| `CODE_AUDIT.md` 含多个历史测试数字和旧四源表述 | 当前源码和 A1 测试 | 只迁移长期有效的模块边界；历史数字随归档保留 |
| 2026-12-11 复审写四源和 457 tests | 历史基线 | 明确归档为历史，不作为当前三源运行事实 |

## 6. 文档状态源职责

- 项目规则：根 `AGENT.md`
- 阶段 A 当前状态：本文件
- 当前产品最终验收：`doc/FINAL_ACCEPTANCE.md`
- 代码稳定契约：`code/README.md`
- 当前开发流程：`doc/DEVELOPMENT_WORKFLOW.md`
- 文档职责索引：`doc/DOC_INDEX.md`
- 文档结构变更：`doc/CHANGELOG.md`
- 历史批次和早期验收：`doc/archive/history/`
- 阶段 B 论文状态：`thesis/plan/STATE.md`，由 B0 创建

## 7. 恢复顺序

1. 运行 `git status --short --branch` 和 `git log -5 --oneline --decorate`，确认 A1 本地提交存在且工作树干净。
2. 读取根 `AGENT.md`、本文件、`doc/DOC_INDEX.md` 和调度员下发的当前任务卡。
3. 修改代码前读取 `code/README.md` 和 `doc/DEVELOPMENT_WORKFLOW.md`。
4. 每批开始先跑完整基线，并把实测结果写回本文件。
5. 需要历史决策时只从 `doc/archive/` 读取，不恢复为活动状态源。

正式入口、环境变量、代码模块、API、数据契约、测试和验收命令统一见 [code/README.md](../code/README.md)。

## 8. A2 执行状态

**状态：** 完成；本批已创建单次本地提交，未 push。

A2 已完成 schema v2 与 v1 自动迁移、损坏/非法结构安全回退提示、`jobId + directionId` 去重、待读/在读/已完成状态、加入时间/状态排序、关键词搜索、Markdown 导出、五秒撤销、清空二次确认、失效任务判定与复制关键词降级、方向键/Enter、空态方向入口、移动安全区、背景滚动锁、焦点循环和焦点恢复。

实现没有引入新状态库，没有修改方向推荐、相关论文排序、检索和报告导出。新增浏览器入口：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS = "true"
npm run acceptance:a2-todos
```

## 9. A1 交接块

**完成项：** 12 份历史文档已归档；`FINAL_ACCEPTANCE.md` 已拆分并收敛；`CODE_AUDIT.md` 与数据规范中的长期有效事实已并入 `code/README.md`；`RESUME_CHECKPOINT.md` 事实已迁移并删除；`DOC_INDEX.md`、`CHANGELOG.md`、根 README、AGENT 和开发工作流的受影响路径与职责已收口；完整测试、构建、编译和链接/路径扫描通过；本批以 `docs: consolidate A1 documentation set` 完成单次本地提交，不 push。

**未完成项：** 本批无。

**风险：** 归档文档的路径引用、未来 `thesis/` 路径和当前活动链接必须在同一个扫描器中区分；不能为了零断链创建 `thesis/` 或恢复已删除的断点文件。

**下一批前提：** A1 本地提交和提交后干净状态确认完成，且未 push；再由调度员启动 A2。

## 10. A2 交接块

**完成项：** 待办持久化升级为带 `version: 2` 的信封结构；v1 数组自动迁移并保留事项；损坏数据回退为空列表且给出中文提示；状态、搜索、两种排序、Markdown 导出、五秒撤销、清空确认、失效卡、离线校验回退、键盘操作、空态入口、移动安全区和焦点/滚动行为均完成并有自动化证据；正式 8000 demo 专项与既有 36 项浏览器矩阵通过；本批以 `feat: upgrade direction todos to schema v2` 完成单次本地提交，不 push。

**未完成项：** 本批无；A2 不承担最终统一 Reviewer，A7 后由调度员安排。

**风险：** 待办仍按设计只存在当前浏览器；失效校验会在面板打开时对每个唯一 job 读取一次结果接口，未来若增加大量跨任务待办应评估更轻量的可用性接口；A2 专项中的失效 404 属于预期浏览器资源日志，其他 console/page error 仍为零。

**下一批前提：** A2 本地提交和提交后干净工作树确认完成，且未 push；调度员再启动 A3。
