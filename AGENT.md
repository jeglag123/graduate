# AGENT.md - 项目宪法与协作约定

> 本文件是仓库唯一总控声明。阶段 A 的当前状态写在 `doc/PROJECT_STATUS.md`，阶段 B 的论文进度写在 `thesis/plan/STATE.md`，两者不重复保存证据数字。不新建第二层 `AGENT.md`。

## 1. 项目定位

文脉 / Research Atlas 是面向本科生和研究生的多源文献趋势分析与选题辅助工作台。系统接入 Crossref、OpenAlex、arXiv，完成统一建模、质量过滤、保守去重、趋势与网络分析、可解释方向推荐，并通过 React + FastAPI 单端口提供响应式 Web 工作台。

产品固定为响应式 Web，不提供手机部署、局域网二维码、`/mobile` 页面或公网部署承诺。390px 仅表示窄窗口回归边界。

非目标：社交、收藏、评论、用户系统、全文阅读器；不得把启发式方向线索表述为自动发现研究空白。

## 2. 事实优先级

1. `code/` 源码、测试和实际命令输出。
2. `doc/PROJECT_STATUS.md`：当前阶段、批次、基线、已知限制和交接。
3. `doc/FINAL_ACCEPTANCE.md`：当前最终验收事实、任务号和证据。
4. `README.md`：产品定位、快速启动、成功标准和边界。
5. `code/README.md`：运行、API、数据契约和模块边界。
6. `DESIGN.md`：视觉、状态、响应式和组件规范。
7. `doc/` 其他活动文档；`doc/archive/` 只用于历史追溯。

冲突时不得静默任选其一。当前状态、产品事实、代码契约和设计规范分别写入对应文件，并在交接块记录未解决冲突。

## 3. 目录与写入边界

| 目录或文件 | 职责 | 可写阶段 |
|---|---|---|
| `code/` | 源码、配置、测试、启动脚本 | 阶段 A |
| `doc/` | 当前状态、最终验收、用户手册、演示、索引和变更日志 | 阶段 A |
| `doc/archive/` | 已执行计划、历史状态和设计快照，只用于追溯 | 阶段 A 仅移入或机械修链接 |
| `thesis/` | 论文任务卡、文献、证据、正文、图和构建脚本 | 阶段 B |
| `文档/` | 最终交付导出区，只放成品 | 人工导出 |
| 根目录活动文档 | `AGENT.md`、`README.md`、`DESIGN.md` | 阶段 A 治理任务 |

阶段 A 期间不写论文正文；阶段 B 期间不修改 `code/`。PowerShell 中的仓库路径必须加引号，读写中文文本时显式使用 UTF-8。

## 4. 阶段与批次门禁

当前阶段以 `doc/PROJECT_STATUS.md` 为准；进入阶段 B 后以 `thesis/plan/STATE.md` 为准。

阶段 A 按 `A00 -> A0 -> A1 -> ... -> A8 -> A9` 串行推进，每批只完成当前任务卡。

- A8 已收敛响应式 Web、来源健康和 sticky 标题缺陷。
- A9 只做活动文档总合并、最终 Web 验收、一次双 Reviewer 审查、修复和提交。
- B0 论文骨架已提交，但 B01 暂停。
- 只有 A9 全部门禁通过并 push，且用户明确批准后，才可启动 B01。

不得在本批提前启动下一阶段、修改 `thesis/` 或在未获批准时创建论文正文。

## 5. 开发、基线与验收

开工前先检查 `git status --short --branch` 和近期提交，再冻结当前基线。完整 Python 与前端门禁：

```powershell
cd "code"
python -m pytest
python -m compileall src web app.py
python -m pyflakes src web app.py
python -m vulture src web app.py --min-confidence 80

cd "frontend"
npm test
npm run typecheck
npm run build

cd "../.."
git diff --check
```

1. 记录每项退出码、通过数和耗时；改后结果不得下降。
2. 修缺陷必须先补可复现用例或验收断言，确认原实现失败，再做最小修复。
3. 没有测试覆盖的行为不做顺手重构；必须重构时先补特征测试。
4. 新增或改变行为前，在当前任务或状态文件写明输入、输出、失败状态和验收标准。
5. 失败、网络受限或依赖缺失必须如实记录，不能把缓存、旧任务或假失败器写成语境未声明的通过。

浏览器验收至少覆盖正式入口、常见桌面与窄窗口、加载/空态/部分失败/终态失败、键盘焦点、console error、页面横向溢出、文字裁切和控件重叠。正式产品只验证 `127.0.0.1:8000`；5173 仅限显式开发模式，8043 仅限假 fetcher 隔离验收。

当前浏览器入口：

```powershell
cd "code/frontend"
$env:WENMAI_HEADLESS = "true"
npm run acceptance:a8
npm run acceptance:a8-source-health
npm run acceptance:a4
npm run acceptance:a2-todos
```

重复索引、公开窗口、CSV 安全、来源状态和错误分类等跨模块行为变更时，需同时运行对应后端与前端契约。

### Git 与批次安全

1. 阶段 A 批次串行执行；前一批未通过验收，不得提前启动下一批。
2. 保留用户、并行批次和未知来源的无关改动；只修改当前任务允许的文件。
3. 禁止使用 `git reset --hard`、`git checkout --` 等破坏性回退，除非用户明确要求并确认目标。
4. 提交前逐项审查差异，证明每个改动属于当前批次；不得把无关文件卷入提交。
5. 临时文件只放 `.tmp/` 或明确的忽略目录，不提交缓存、构建产物、截图和调试输出。
6. 批次结束运行 `git status --short`；提交后工作树必须干净，只保留明确的后续任务。

## 6. 单一事实源与文档

1. 一个事实只存一处。当前阶段、基线、限制和交接只写 `PROJECT_STATUS.md`；最终验收任务号和证据只写 `FINAL_ACCEPTANCE.md`。
2. 代码稳定契约只写 `code/README.md`；视觉、状态和组件规范只写 `DESIGN.md`；产品定位和快速入口只写 `README.md`。
3. `doc/DOC_INDEX.md` 只写职责、读者、更新时机和归档入口；`doc/CHANGELOG.md` 只记录结构变更与事实迁移。
4. 删除或合并含有效事实的文档前，必须迁入幸存文件或在 `doc/archive/` 保留原文，并在 `CHANGELOG.md` 记录来源、目标和原因。
5. `doc/archive/history/BATCH_STATUS.md` 承担 Batch 1-32 历史；A5-A8 过程见 `doc/archive/history/PROJECT_STATUS_A5_A8.md`。
6. 活动 Markdown 本地链接必须为零失效；归档只修移动造成的机械路径，不改历史结论。

## 7. 论文、证据与引用

1. 每条参考文献必须实际请求 Crossref、OpenAlex、arXiv 或 DBLP，核验返回成功且题名、作者、年份一致后写入 `thesis/refs/refs_verified.csv`；正文只引用 `verified=true` 的条目。
2. 禁止凭记忆写 DOI、卷期、页码或出版社。不可核验的引用不得进入正文。
3. 每个数字必须指向 `thesis/data/evidence.csv` 的一行，包含指标、值、单位、源文件、定位和采集时间；无来源就删除，不估算、不补空。
4. 数据图使用 matplotlib，架构流程图使用 Mermaid 或 Graphviz，界面图使用真实截图；生成式图像不得表达实验数据或系统真实结构。
5. 最终 docx 由 `thesis/build_docx.py` 生成，需要交付时再复制到 `文档/`。
6. 正文不得出现 `TODO`、`待补充`、`XXX` 或用“可能显著”等表达掩盖证据缺失。

## 8. 技能发现与回退

根宪法不硬编码易漂移的技能名称。阶段 B 开始时重新探测实际可用技能、能力和最小冒烟结果，并更新 `thesis/plan/skills-inventory.md`；该文件是未来权威清单。

任务按能力类别匹配：计划分解、文献检索、元数据核对、图谱分析、统计可视化、概念图像、完成前验证。某类别不可用时，使用仓库三源 fetcher、matplotlib/SVG、项目测试和浏览器验收等明确回退，并在交接块标注“未使用技能”。

A8 时期的具体字段和流程保存在 `doc/archive/history/SKILL_EXECUTION_GUIDE_A8.md`，不把宿主历史技能名当作永久契约。

## 9. 验收、交接与完成

每批必须逐条对照完成判据，记录可复现命令、退出码、通过数、任务号、证据路径和未执行项。每批结束写入：

```text
完成项：
未完成项：
风险：
下一批前提：
```

一个批次只有同时满足以下条件才算完成：

1. 完成判据逐条通过。
2. 基线结果没有下降。
3. 缺陷有失败优先回归证据。
4. 浏览器或任务证据可复查。
5. 状态、验收和交接块已更新。
6. 没有越界修改，`git status` 只包含本批差异。
7. 提交完成且工作树干净。
8. 下一批前提明确。

同一批连续两轮验收失败即停止，报告根因和两条可行替代路径，不进行第三次盲试。

## 10. 禁止事项

禁止伪造引用、DOI、测试数字或验收结论；禁止修改 `thesis/` 来绕过阶段 A 门禁；禁止未经确认删除含独有事实的文档；禁止把生成式图片当作实验数据图；禁止提交凭据、完整环境、构建产物或临时截图；禁止修改全局环境变量；禁止一批跨两个阶段。
