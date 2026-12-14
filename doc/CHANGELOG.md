# 文档结构变更记录

## 2026-12-14 - A9 文档收敛与 Web-only 收口

- 活动 Markdown 白名单由 A8 的 13 份收敛为 10 份：`AGENT.md`、`README.md`、`DESIGN.md`、`code/README.md`、`doc/PROJECT_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`doc/USER_GUIDE.md`、`doc/DEMO_SCRIPT.md`、`doc/DOC_INDEX.md`、`doc/CHANGELOG.md`。
- 移动 `PRODUCT.md` -> `doc/archive/history/PRODUCT_A8.md`。产品定位、受众、核心任务、30 秒检索、来源区分、桌面与窄窗口成功标准、非目标和产品名已并入根 `README.md`，归档原文保留完整旧文。
- 移动 `doc/DEVELOPMENT_WORKFLOW.md` -> `doc/archive/history/DEVELOPMENT_WORKFLOW_A8.md`。改前基线命令、失败优先测试、浏览器验收、数据证据、交接和完成标准并入 `AGENT.md`；运行与测试入口、API/数据契约保留在 `code/README.md`。
- 移动 `doc/SKILL_EXECUTION_GUIDE.md` -> `doc/archive/history/SKILL_EXECUTION_GUIDE_A8.md`。通用技能发现与回退规则保留在 `AGENT.md`；具体清单字段、能力类别、冒烟步骤和回退路径保留在归档；阶段 B 未来权威明确为 `thesis/plan/skills-inventory.md`。
- 移动 `doc/PROJECT_STATUS.md` -> `doc/archive/history/PROJECT_STATUS_A5_A8.md`，再新建活动状态。A5-A8 的详细实现、真实任务号、浏览器过程、风险和历史交接原文全部保留在归档；活动文件只保留当前产品基线、A9 基线与最终验证、A9 文档分工、已知限制、B01 门禁、历史索引和交接。
- 移动 `doc/FINAL_ACCEPTANCE.md` -> `doc/archive/history/FINAL_ACCEPTANCE_A6_A8.md`，再新建活动验收。A6-A8 的详细过程、旧移动入口、A7/A8 重复边界、任务号和证据原文全部保留在归档；活动文件只保留当前 Web-only 验收入口、六档矩阵、来源健康四态、A4 回归、A8 继承证据、A9 最终证据和限制。
- 移动 `DESIGN.md` -> `doc/archive/design/DESIGN_A8_FULL.md`，再新建活动设计系统。归档保留 A8 时期视觉规范、Batch 18/20/21/22/23/24 实现状态和前端文件清单；活动文件只保留视觉、状态、响应式、组件、可访问性和 Web-only 边界。
- 移动 `code/README.md` -> `doc/archive/audit/CODE_README_A8.md`，再新建活动代码说明。归档保留 A4/A7/A8 过程、精确测试数字和历史验收说明；活动文件只保留运行、API、数据契约、模块边界、测试入口和长期限制。
- 根 `README.md` 合并产品定义并保持 148 行，低于 200 行上限；删除独立 `PRODUCT.md` 活动入口，新增项目宪法、文档索引和变更记录导航。
- `doc/DOC_INDEX.md` 重写为 51 行，逐项记录 10 份活动文档的一句话职责、读者和更新时机；归档按目录汇总。
- `doc/USER_GUIDE.md` 与 `doc/DEMO_SCRIPT.md` 统一为“窄窗口 Web”措辞；截图资产 `13-mobile-auto-load.png` -> `13-narrow-auto-load.png`、`14-mobile-pull-refresh.png` -> `14-narrow-pull-refresh.png`，图片内容和历史来源映射不变。
- 扩展 `a8-source-health-acceptance.mjs` 为真实空结果、部分失败、质量过滤和全成功四态；新增失败优先契约要求 4 个状态乘 2 档视口共 8 项检查，并记录空态“空结果”和数值标签不拦截 tooltip。
- 修复 Reviewer A 发现的过滤态 tooltip 假阳性：验收器改为按来源定位 Crossref 过滤柱，并断言 `Crossref`、`质量过滤 10`、`占位题名 10`；A9 最终报告已证明实际悬停来源为 Crossref。
- 统一来源健康状态文案为“成功 / 空结果 / 失败 / 质量过滤”；限流、网络受限、超时和取消保留为失败子类型，取消态使用失败色和明确取消说明。
- 移除来源健康冗余字段与魔法索引，图表直接引用 `SOURCE_HEALTH_STATE_STYLES.filtered.color`；窄窗口 `data-testid`、导航 ARIA 和 CSS 类由 `mobile-*` 改为 `narrow-*` / `compact-*`。
- 修复 Reviewer B 发现的治理与归档问题：`AGENT.md` 恢复串行批次、保留无关改动、禁止破坏性回退、`.tmp/` 和干净工作树规则；删除最终验收中的重复 A8 证据块；归档状态改为“A8 当时开发流程”，不冒充当前流程。
- A9 两次独立只读 Reviewer 共发现 0 Critical、2 Important、6 Minor；全部修复并以失败优先前端契约或 A9 文档静态契约关闭，未开启第三 Reviewer。
- 最终门禁为 `pytest 597 passed`、`npm test 105 passed`、typecheck/build/compileall/pyflakes/vulture/diff check 通过；全仓 Markdown 相对链接与活动当前路径失效 0。
- 新增归档快照均带明确“非当前事实源”说明。A6 手机入口、`-Lan`、二维码、局域网和公网说明只保留在历史归档，不再作为当前能力。
- 原因：在不丢失独有事实的前提下，把产品、运行、状态、验收、设计和文档治理各自收敛到单一职责；减少 A5-A8 过程重复，使 README、索引、最终文档集合和 Web-only 产品边界一致。

## 2026-12-14 — A8 Web-only 收敛与来源健康重构

- 移动 `doc/MOBILE_ACCESS.md` → `doc/archive/history/MOBILE_ACCESS_A6.md`，保留 A6 的 `-Lan`、二维码、局域网、防火墙和隧道历史说明，并在文首标注这些入口已由 A8 下线；不修改其余历史结论。
- 更新 `doc/PROJECT_STATUS.md`，记录阶段 A 因 Web-only 收尾重新开启、当前批次 A8、B01 暂停、A8/A9 门禁、改前基线和本轮验证/交接事实。
- 更新 `doc/FINAL_ACCEPTANCE.md`、`README.md`、`code/README.md`、`DESIGN.md`、`doc/USER_GUIDE.md`、`doc/DEMO_SCRIPT.md`、`doc/DEVELOPMENT_WORKFLOW.md` 和根 `AGENT.md`，删除活动入口中的 `-Lan`、二维码、`/mobile` 表述，保留 390px 响应式 Web 边界。
- 更新 `doc/DOC_INDEX.md`，活动 Markdown 白名单由 14 份收敛为 13 份；A6 手机访问只作为 `archive/history/MOBILE_ACCESS_A6.md` 历史入口。
- 新增 `frontend/scripts/a8-source-health-acceptance.mjs` 和 `acceptance:a8-source-health`，记录全成功、部分失败、质量过滤三状态各两档截图。
- 删除 A6 移动诊断组件、A6 前端/后端专项测试和接受脚本，保留通用 SPA、health、capabilities、静态资源、响应式矩阵与 A4 窄窗口工作流。
- 原因：产品只交付 Web 端，必须移除手机部署导向功能，同时让来源健康四状态和计数语义可验证、可截图、可继续维护。

## 2026-12-14 — A7 阶段 A 总验收与收尾

- 更新 `doc/FINAL_ACCEPTANCE.md`，记录 A7 改前基线、真实三源部分失败与一次重试事实、六档浏览器、异常任务、正式入口、文档/安全/冗余检查、证据目录和统一审查门禁。
- 更新 `doc/PROJECT_STATUS.md`，记录 A7 实测触控缺陷、失败优先契约、`/mobile` 六档扩展、真实与缓存任务边界、完整验收数字和最终交接要求。
- 更新 `doc/DOC_INDEX.md`，明确 7 份执行文档、根治理/产品文档、`code/README.md` 和 3 份用户文档组成活动白名单；`doc/archive/` 只作历史追溯。
- 更新 `code/README.md`，同步 A6 `/mobile` 六档验收入口、A7 自动化数量、真实检索边界和最终验收命令。
- 新增仅验收使用的 `code/frontend/scripts/acceptanceChecks.mjs`，统一原始 40px、裁切、重叠和 Tab 顺序断言；补充 A7 Reviewer 要求的失败优先测试。
- 修复方向证据摘要被 `line-clamp` 纵向裁切、移动待办按钮 36px 宽、适配器超时退化、OpenAlex 受限网络标记丢失和混合全源失败误归类。
- 未新增活动文档，未移动或改写 `doc/archive/`，未恢复 Semantic Scholar，未启动 B0。
- 原因：在阶段 A 收尾前形成一次可复核的总验收记录，并明确历史归档不能替代当前事实源。

## 2026-12-14 — A6 手机入口与自检

- 新增 `doc/MOBILE_ACCESS.md`，集中说明 `-Lan`、二维码、可信同网段连接、防火墙命令、Public/Private 网络配置文件、系统代理、Uvicorn host、端口排查树、安全边界和 `cloudflared` 临时备用通道。
- 更新根 `README.md`、`doc/USER_GUIDE.md`、`code/README.md`、`DESIGN.md`、`doc/DEVELOPMENT_WORKFLOW.md`、`doc/DOC_INDEX.md`、`doc/FINAL_ACCEPTANCE.md` 和 `doc/PROJECT_STATUS.md` 的 A6 入口与验收记录。
- 原因：把手机访问从手工 `0.0.0.0` 说明升级为可执行的正式启动入口和 React 自检路径，同时不把临时局域网或公网隧道误写成长期部署方案。

## 2026-12-14 — A5 介绍与使用说明

- 重写根 `README.md` 为对外介绍与入口文档，保留一句话定位、核心能力、六视图、技术架构、三步启动、离线演示、手机/内网访问、常见问题和文档导航；移除当前批次、完整测试数字和历史过程。
- 新增 `doc/USER_GUIDE.md`，按启动、检索、六个分析视图、论文/BibTeX/GB/T、方向待办 v2、导出分享、移动端和错误恢复组织操作说明。
- 新增 `doc/DEMO_SCRIPT.md`，提供总计 300 秒的答辩演示路径和断网切离线 demo 的备用路径。
- 新增 `doc/assets/user-guide/`，固定复制 14 张 A3/A4 正式 8000 验收截图；不重新生成界面，不修改产品代码。
- 更新 `README.md`、`DOC_INDEX.md`、`FINAL_ACCEPTANCE.md` 和 `PROJECT_STATUS.md` 的 A5 入口、职责和验收记录；未修改 `doc/archive/`。
- 原因：形成对外介绍、用户操作和现场演示三条稳定入口，同时保持当前状态、证据和历史的单一事实源。

## 2026-12-14 — A00 治理修订

- 重写根 `AGENT.md`，作为仓库唯一项目宪法；补充阶段写入边界、基线冻结、A0/A7/B0 门禁、单一事实源、论文证据和技能发现规则。
- 删除 `code/AGENT.md`。其中仍有效的代码目标、模块接口、数据质量、测试覆盖、前端状态、逻辑自检、单端口运行和提交要求已迁入根 `AGENT.md` 第 1、5、9、10 节及 `doc/DEVELOPMENT_WORKFLOW.md` 第 3–8 节；Streamlit 主界面、Plotly 主可视化、旧推荐目录结构和过期技术栈描述未迁移。
- 删除 `doc/AGENT.md`。其中仍有效的文档证据、三源检索记录、保守去重、作者对齐、分析文档、论文证据和文档验收要求已迁入根 `AGENT.md` 第 1、6、7 节及 `doc/DEVELOPMENT_WORKFLOW.md` 第 5、7 节；历史目录建议由 `doc/DOC_INDEX.md` 在 A1 统一重建，论文正文的详细阶段规则留待 B0 建立状态骨架。
- 原因：消除多层 Agent 声明造成的事实漂移，使项目规则、阶段状态和论文进度分别拥有唯一事实源。

## 2026-12-14 - A1 文档整合

- 移动 `doc/01_开题方案_简版.md` → `doc/archive/thesis-input/01_开题方案_简版.md`；研究背景、内容、路线和预期成果原样保留，留给 B0 读取。
- 移动 `doc/02_执行计划与实施流程.md` → `doc/archive/plans/02_执行计划与实施流程.md`；作为初始执行计划历史保留。
- 移动 `doc/03_论文框架与参考文献方向.md` → `doc/archive/thesis-input/03_论文框架与参考文献方向.md`；七章论文结构、评价和参考文献方向原样保留，留给 B0 读取。
- 移动 `doc/BATCH_STATUS.md` → `doc/archive/history/BATCH_STATUS.md`；Batch 1-32 的提交哈希、测试数字、失败过程、任务号、截图路径和交接全部保留；当前状态职责迁入 `doc/PROJECT_STATUS.md`。
- 移动 `doc/DEVELOPMENT_BATCH_PLAN.md` → `doc/archive/plans/DEVELOPMENT_BATCH_PLAN.md`；Batch 1-12 历史计划原样保留。
- 移动 `doc/IMPLEMENTATION_PLAN.md` → `doc/archive/plans/IMPLEMENTATION_PLAN.md`；初始任务拆解和旧 Streamlit 路径作为历史保留。
- 移动 `doc/OPTIMIZATION_BATCH_PLAN_V2.md` → `doc/archive/plans/OPTIMIZATION_BATCH_PLAN_V2.md`；Batch 19-29 计划原样保留。
- 移动 `doc/PLAN.md` → `doc/archive/plans/PLAN.md`；总体项目计划和论文输入线索原样保留。
- 移动 `doc/WEB_REDESIGN_BATCH_PLAN.md` → `doc/archive/plans/WEB_REDESIGN_BATCH_PLAN.md`；Batch 13-18 Web 重构计划原样保留。
- 移动 `doc/REVIEW_FINDINGS_2026-12-11.md` → `doc/archive/reviews/REVIEW_FINDINGS_2026-12-11.md`；复审基线、P0/P1 问题和修复归属原样保留。
- 移动 `doc/DATA_MODEL_AND_INTERFACE_SPEC.md` → `doc/archive/design/DATA_MODEL_AND_INTERFACE_SPEC.md`。当前五类实体、接口、归一化、去重、引用、公开窗口和数据流约束已按源码核验后并入 `code/README.md`；旧规范作为设计历史保留。
- 移动 `doc/CODE_AUDIT.md` → `doc/archive/audit/CODE_AUDIT.md`。生产、legacy、仅测试/验收分类、运行入口边界和长文件保留原因已并入 `code/README.md`；历史审计数字保留在归档。
- 拆分并压缩 `doc/FINAL_ACCEPTANCE.md`：活动文件只保留当前 Batch 32 产品验收、固定入口、任务号、六视口矩阵、A1 基线和证据边界；Batch 18-31 详细正文移入 `doc/archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md`，不再与活动文件双写。
- 删除 `doc/RESUME_CHECKPOINT.md`，不归档。恢复顺序迁入 `doc/PROJECT_STATUS.md`，正式入口、命令和证据边界迁入 `code/README.md`，其余入口由 `doc/DOC_INDEX.md` 承担。
- 重写 `doc/DOC_INDEX.md` 为活动文档与归档目录索引；删除 224 行盘点、相似度和一次性扫描细节，不再复制当前状态数字。
- 更新 `README.md`、`AGENT.md`、`doc/PROJECT_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`doc/DEVELOPMENT_WORKFLOW.md` 和 `code/README.md` 的受影响链接与状态源职责。
- 原因：把阶段 A 活动文档收敛为 7 份执行文档，把历史计划、执行记录和论文输入稳定归档，消除重复状态与过期路径，同时保留可追溯事实。
