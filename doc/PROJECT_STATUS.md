# 项目当前状态

**更新时间：** 2026-12-14

**当前阶段：** 阶段 A — 项目收尾

**当前批次：** A00 治理修订

**基线提交：** `dde8c2d`

## 当前交付状态

- Batch 32 已完成独立验收并提交，提交为 `dde8c2d fix: close Batch 32 final review findings`。
- 产品为 React + FastAPI 单端口工作台，正式入口为 `http://127.0.0.1:8000`。
- 活动检索来源固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 只保留历史结果兼容。
- Batch 32 的活动版本、验收任务号、浏览器矩阵和真实三源结果保存在 `doc/FINAL_ACCEPTANCE.md`。
- A00 已完成根宪法、子级 Agent 迁移、文档引用和状态源治理；提交完成后工作树必须干净。

## A00 基线

以下结果在干净基线 `dde8c2d` 上取得：

| 命令 | 结果 | 耗时或说明 |
|---|---|---|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 27.46 s |
| `npm test` | 69 passed | 1.77 s |
| `npm run typecheck` | exit 0 | 1.09 s |
| `npm run build` | exit 0 | 1.86 s |
| `python -m compileall src web app.py` | exit 0 | 全部模块可编译 |
| `git diff --check` | exit 0 | 仅有既有 LF/CRLF 提示 |

A00 最终复验结果（2026-12-14）：

| 检查项 | 改前 | A00 最终结果 | 结论 |
|---|---|---|---|
| `python -m pytest` | 577 passed | 577 passed，1 个既有 Starlette/httpx 警告，26.02 s | 未下降 |
| `npm test` | 69 passed | 69 passed，0 failed | 未下降 |
| `npm run typecheck` | exit 0 | exit 0 | 通过 |
| `npm run build` | exit 0 | exit 0，2907 modules，构建后无额外跟踪改动 | 通过 |
| `python -m compileall src web app.py` | exit 0 | exit 0 | 通过 |
| Markdown 相对链接扫描 | 未执行 | 100 个 Markdown 文件，11 个相对文件链接，失效 0 | 通过 |
| 根宪法静态扫描 | 未执行 | 未发现固定版本、Batch 号或硬编码技能名 | 通过 |
| Agent 文件扫描 | 3 | 仅根 `AGENT.md`，其余 0 | 通过 |
| 活跃文档旧路径扫描 | 未执行 | 迁移记录外引用 `code/AGENT.md`、`doc/AGENT.md` 为 0 | 通过 |
| `git diff --check` | exit 0 | exit 0，仅有既有 LF/CRLF 提示 | 通过 |

完整测试数量与干净基线一致，没有下降。构建前后的已跟踪文件状态一致，没有新增构建产物改动。

## A00 迁移映射

| 已删除文件 | 仍有效事实的新位置 | 未迁移内容及原因 |
|---|---|---|
| `code/AGENT.md` | 根 `AGENT.md` 第 1、5、9、10 节；`doc/DEVELOPMENT_WORKFLOW.md` 第 3–8 节 | 代码目标、模块接口、数据质量、测试覆盖、前端状态、逻辑自检和提交要求已迁移；Streamlit 主界面、Plotly 主可视化、旧推荐目录结构和过期技术栈描述未迁移 |
| `doc/AGENT.md` | 根 `AGENT.md` 第 1、6、7 节；`doc/DEVELOPMENT_WORKFLOW.md` 第 5、7 节 | 文档证据、三源检索记录、保守去重、作者对齐、分析文档、论文证据和文档验收要求已迁移；旧目录建议由 A1 的 `doc/DOC_INDEX.md` 重新建立 |
| `doc/SKILL_EXECUTION_GUIDE.md` 旧内容 | 新 `doc/SKILL_EXECUTION_GUIDE.md` | 硬编码技能名和 Streamlit 前端指引不再作为契约 |

详见 `doc/CHANGELOG.md`。

## 事实冲突与处理

| 冲突 | 权威来源 | 处理 |
|---|---|---|
| 旧 `PROJECT_STATUS.md` 停留在 Batch 30 | `doc/FINAL_ACCEPTANCE.md`、测试输出 | 本文件更新为 Batch 32 已验收、A00 当前 |
| `code/README.md` 曾写 Batch 1-31 | `doc/FINAL_ACCEPTANCE.md`、Git 提交 | 改为引用本状态文件，不再复制批次数字 |
| A0 要求“不改任何文件”又要求生成 DOC_INDEX | 用户确认 | A0 只允许新增 `doc/DOC_INDEX.md`，不改、移动或删除既有文件 |
| 多层 `code/AGENT.md`、`doc/AGENT.md` 与根宪法漂移 | 根 `AGENT.md` | 迁出有效约束后删除子级 Agent |
| A7“自动进入 B”与 B0“暂停汇报” | 用户确认 | A7 通过并 push 后自动启动 B0；B0 完成骨架和冒烟后暂停 |

## 状态源职责

- 项目规则：根 `AGENT.md`
- 阶段 A 当前状态：`doc/PROJECT_STATUS.md`
- 阶段 B 论文状态：`thesis/plan/STATE.md`（B0 创建）
- 历史批次：`doc/BATCH_STATUS.md`，A1 合并前不再作为当前状态源
- 文档职责索引：`doc/DOC_INDEX.md`（A0 创建初稿，A1 完成终版）
- 文档结构变更：`doc/CHANGELOG.md`

## 下一批

**A0 基线冻结与盘点**

只允许新增 `doc/DOC_INDEX.md` 初稿。需要盘点全部 Markdown、文本和 CSV 的路径、行数、修改时间、引用关系，并标出重叠文档、失效引用、过期计划和同名文件；不得删除或移动既有文件。

## 交接块

**完成项：** Batch 32 已独立验收并提交；根 `AGENT.md` 已成为唯一总控文件；两个子级 Agent 的有效约束已迁入根宪法和 `doc/DEVELOPMENT_WORKFLOW.md` 并删除原文；CHANGELOG、状态源、阶段门禁和活跃路径已收口；完整验证与静态验收通过。

**未完成项：** 本批无；A0 文档盘点和 `doc/DOC_INDEX.md` 初稿未启动，留给下一独立对话。

**风险：** 现有计划类文档仍有状态和目录重叠，A1 前容易误把历史计划当作当前事实；必须在 A0/A1 用索引和失效链接扫描收口。

**下一批前提：** A00 以 `docs: establish A00 project constitution` 完成单次本地提交且工作树干净；新开独立对话执行 A0，只允许新增 `doc/DOC_INDEX.md` 初稿。
