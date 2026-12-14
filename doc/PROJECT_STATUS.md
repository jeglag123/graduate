# 项目当前状态

**更新时间：** 2026-12-14
**当前阶段：** 阶段 A - 最终文档收敛与 Web 验收
**当前批次：** A9 文档合并、最终 Web 验收与阶段 A 收口（完成）
**产品基线：** Batch 32 + A2 待办 v2 + A3 质量修复 + A4 引用与窄窗口工作流 + A7 总验收修复 + A8 Web-only 与来源健康
**代码起点：** `f6ee7a7 fix: focus A8 on web source health`
**论文骨架：** `4f32c26 docs: initialize thesis workspace`（B01 暂停）
**API / 前端版本：** `batch-32` / `0.32.0`

## 当前事实

- 正式入口固定为 `http://127.0.0.1:8000`，同时提供 React 构建产物和 `/api`。
- 活动来源固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 只允许历史结果只读兼容。
- 产品固定为响应式 Web 工作台，不提供 `-Lan`、二维码、`/mobile` 页面或公网部署方案。
- 390x844 仅表示窄窗口 Web 回归边界，不是独立移动端产品。
- A9 只改活动文档、执行 Web 最终验收、一次性双 Reviewer 审查和必要修复；不新增产品功能，不启动 B01。

## A9 改前基线

2026-12-14 在干净工作树 `f6ee7a7` 上冻结，分支为 `main...origin/main [ahead 2]`。`thesis/` 保持 `4f32c26` 内容，未修改。

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 592 passed，1 个既有 Starlette/httpx 警告 | 29.29 s |
| `npm test` | 102 passed，0 failed | 1.70 s |
| `npm run typecheck` | exit 0 | 0.51 s |
| `npm run build` | exit 0，2929 modules，构建后无额外跟踪文件 | 0.98 s |
| `python -m compileall src web app.py` | exit 0 | 0.06 s |
| `python -m pyflakes src web app.py` | exit 0 | 0.41 s |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出 | 0.26 s |
| `git diff --check` | exit 0 | 0.04 s |

## A9 文档收敛

活动 Markdown 从 A8 的 13 份收敛为 10 份：

1. `AGENT.md`
2. `README.md`
3. `DESIGN.md`
4. `code/README.md`
5. `doc/PROJECT_STATUS.md`
6. `doc/FINAL_ACCEPTANCE.md`
7. `doc/USER_GUIDE.md`
8. `doc/DEMO_SCRIPT.md`
9. `doc/DOC_INDEX.md`
10. `doc/CHANGELOG.md`

合并与分工：

- 产品原文的产品定位、受众、成功标准和非目标并入根 `README.md`，完整快照归档。
- `DEVELOPMENT_WORKFLOW.md` 的基线、测试、浏览器与交接规则并入 `AGENT.md` 和 `code/README.md`，原文归档。
- `SKILL_EXECUTION_GUIDE.md` 的通用发现规则保留在 `AGENT.md`，具体字段和类别原文归档；未来权威为 `thesis/plan/skills-inventory.md`。
- `PROJECT_STATUS.md` 的 A5-A8 长篇过程移入 `doc/archive/history/PROJECT_STATUS_A5_A8.md`。
- `FINAL_ACCEPTANCE.md` 的 A6-A8 重复过程和旧移动入口说明移入 `doc/archive/history/FINAL_ACCEPTANCE_A6_A8.md`。
- `DESIGN.md` 的活动正文只保留视觉、状态、响应式和组件；A8 全文与历史实现清单移入 `doc/archive/design/DESIGN_A8_FULL.md`。
- `code/README.md` 只保留运行、API、数据契约、模块边界和限制；A8 全文快照移入 `doc/archive/audit/CODE_README_A8.md`。

当前阶段事实只写本文件；最终任务号、视口矩阵和证据只写 [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md)。文档职责见 [DOC_INDEX.md](DOC_INDEX.md)，移动与事实迁移见 [CHANGELOG.md](CHANGELOG.md)。

## 继承的 A8 Web-only 事实

- 首屏结果标题和运行中任务标题使用 sticky 头栏滚动净空；A8 六档遮挡为 0。
- 顶部 Web 操作图标均有可见 SVG、tooltip 和可访问名称。
- 来源健康四状态为“成功 / 空结果 / 失败 / 质量过滤”，列表、图表、tooltip、表格替代和概览共享 `sourceHealth` 视图模型。
- 来源健康使用单行质量保留与质量过滤堆叠条；数值标签不拦截 tooltip 悬停。
- `/api/health`、`/api/capabilities`、SPA 深链和静态资源契约保留。
- 三源之外没有恢复 Semantic Scholar。

## A9 三轮独立最终 E2E

2026-12-14 在正式 `http://127.0.0.1:8000` 连续完成三轮独立 Microsoft Edge Web E2E。每轮使用全新浏览器上下文、独立本地存储、独立 demo 和独立真实三源任务；三轮全部通过，未发现产品缺陷，未出现未预期 console error 或 page error。

| 轮次 | 开始时间 | 真实任务 | 状态 / 公开论文 | demo 任务 | 最近查询任务 | 截图 |
|---|---|---|---|---|---|---:|
| Run 1 | 20:11:16 +08:00 | `88a5185501de4115a9e9deaed02bc318` | completed / 48 | `13347f20ce9c459ab624455fc6ee48f9` | `a5bafce4fdac4326a76405754ad39d0b` | 151 |
| Run 2 | 20:19:34 +08:00 | `7181f143f5494efe92c3cbb373de50a7` | completed / 48 | `e78d881620ee4157ad7a1f065036fab7` | `0c289f8b2004486cb44f25df5e089f02` | 151 |
| Run 3 | 20:29:07 +08:00 | `0a61bcb2cebf4ffb95b80f5c62d2905d` | completed / 48 | `a11c8aafde3c45bc9ec7506e3a7c8787` | `004dae1f9d924c99baf6892f1a64601c` | 151 |

三轮真实检索条件均为 `software testing`、2021–2026、三源各 20 条；三次 Crossref、OpenAlex、arXiv 均为 success。每轮覆盖入口、表单校验、六视图、来源健康四态、论文筛选与导出、详情/GB/T、待办 v2、报告分享、最近查询、五档必测视口、8043 异常恢复和静态 404；8043 在每轮后关闭，正式服务始终仅监听 8000。

证据根目录：

```text
C:\Users\JJ\Documents\Codex\2026-12-14\api-14\outputs\wenmai-final-e2e\run1\
C:\Users\JJ\Documents\Codex\2026-12-14\api-14\outputs\wenmai-final-e2e\run2\
C:\Users\JJ\Documents\Codex\2026-12-14\api-14\outputs\wenmai-final-e2e\run3\
```

## A9 最终 Web 验收（专项基线）

正式 8000 六档矩阵使用 demo 任务 `c83d26c163e44adbb36921e120860d2a`：

- 66 个“视口 x 视图/扩展面板/焦点/sticky”条目通过。
- 59 张唯一 PNG，console error 0。
- 横向溢出、文字裁切、控件重叠和原始尺寸小于 40px 均为 0。
- 六档 sticky overlap 均为 0；顶部 3 个 Web 操作均有可见图标、tooltip 和无障碍名称。
- `/mobile` 只进入通用 SPA fallback，不渲染移动自检页；移动入口链接数为 0。

来源健康四态：

| 状态 | 任务 |
|---|---|
| 成功 | 离线 demo `26e9db818f9540788aede59ec5fb4be0` |
| 空结果 | `7de29614775c47c9a14d59fe668c4c3b` |
| 部分失败 | `8a279d0f212449ffb49791661042c735` |
| 质量过滤 | `014d80b4084f4ca5a45481c93adb029d` |

四态在 `1440x900`、`935x900` 共完成 8 项检查，16 张截图，console error 0；图例、颜色、计数、概述和 tooltip 均来自同一视图模型。空结果与质量过滤未被混读。

A4 使用既有 29 篇结果 `e101af87d25f488bb564e64e5cf41da0`：

- 20 条 BibTeX、20 个唯一 key、5544 bytes。
- GB/T 复制以 `[1]` 开头，真实 DOI 和类型降级可用。
- 触底加载 `20 -> 29`，无 observer 手动降级 `20 -> 29`。
- 下拉刷新失败保留 29 篇，刷新中重复触发被阻止。
- 390px 页面无横向溢出，详情与待办均无冲突，console error 0。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a2740f-f5e1-7c23-8d39-7a6631ccff83\a9-final-production-matrix\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a2740f-f5e1-7c23-8d39-7a6631ccff83\a9-final-production-source-health\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a2740f-f5e1-7c23-8d39-7a6631ccff83\a9-final-production-a4\
```

一次性双 Reviewer 已按授权恰好启动两名，均未修改文件或派生子 Reviewer：

| Reviewer | 范围 | Critical | Important | Minor | 处理 |
|---|---|---:|---:|---:|---|
| A | A8 代码、来源健康、Web-only、安全与冗余 | 0 | 1 | 4 | 全部修复 |
| B | A9 文档迁移、链接/索引、浏览器与入口 | 0 | 1 | 2 | 全部修复 |

Reviewer A 的 Important 是过滤 tooltip 固定悬停第一行导致假阳性；现按来源命中 Crossref 质量过滤柱，并断言 `质量过滤 10`、`占位题名 10`。Reviewer B 的 Important 是 `AGENT.md` 丢失 Git/批次安全规则；现恢复串行批次、保留无关改动、禁止破坏性回退、`.tmp/` 和干净工作树要求。6 个 Minor 均已用静态契约或低风险清理关闭。

最终完整回归：

| 门禁 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 597 passed，1 个既有 Starlette/httpx 警告 | 30.15 s |
| `npm test` | 105 passed，0 failed | 1.57 s |
| `npm run typecheck` | exit 0 | 0.72 s |
| `npm run build` | exit 0，2929 modules，构建后无额外跟踪文件 | 1.35 s |
| `python -m compileall src web app.py` | exit 0 | 1.00 s（与 pyflakes/vulture 合并命令） |
| `python -m pyflakes src web app.py` | exit 0 | 1.00 s（与 compileall/vulture 合并命令） |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出 | 1.00 s（与 compileall/pyflakes 合并命令） |
| `git diff --check` | exit 0 | 0.15 s |
| Markdown 相对链接与活动当前路径 | 失效 0 | — |
| 生产 Web-only 禁用项 | 匹配 0 | — |
| health / capabilities / SPA / 端口 | 8000 production，三源，SPA fallback 200，5173/8043 关闭 | — |

## 已知限制

- 外部学术 API 受网络策略、限流、超时和字段漂移影响；部分失败是合法终态。
- 真实任务号受本地结果保留策略影响，答辩前需准备仍可读取的 completed/partial 任务。
- 当前持久化真实样本没有自引用边；自环展示由隔离 route fixture 验证，不声称本轮上游返回了自环。
- 任务执行器是单进程线程池，多进程部署需要共享队列和跨进程锁。
- 公开结果有论文、关键词、引用、作者、期刊和图窗口限制；完整数据以报告导出为准。
- 方向待办只存在当前浏览器 `localStorage`，不跨设备同步。
- 下拉刷新只读取当前任务快照，不重新请求 Crossref、OpenAlex 或 arXiv。
- Paper 模型没有卷、期、页码和出版社，GB/T 引用不推测缺失字段。
- BibTeX 选择只在当前论文视图和 job 内有效，不持久化。
- 正式服务固定绑定 `127.0.0.1`，不接受局域网或公网访问。
- 历史 A6 移动部署和二维码入口已下线，只从归档追溯。

## B01 门禁

B01 继续暂停。只有以下条件全部满足后，才可由用户明确批准进入阶段 B：

1. A9 文档合并、Web 验收和一次性双 Reviewer 完成。
2. 无未解决 Critical/Important。
3. 完整回归、链接/路径、端口、安全和 diff 检查通过。
4. 本地提交完成，工作树干净。
5. push 成功，本地 `main` 与 `origin/main` SHA 一致。

在用户明确批准前，不得创建论文正文、文献卡、实验章节或继续 B01。

## 历史索引

- Batch 1-32 执行记录：[archive/history/BATCH_STATUS.md](archive/history/BATCH_STATUS.md)
- A5-A8 当前状态原文：[archive/history/PROJECT_STATUS_A5_A8.md](archive/history/PROJECT_STATUS_A5_A8.md)
- A6-A8 最终验收原文：[archive/history/FINAL_ACCEPTANCE_A6_A8.md](archive/history/FINAL_ACCEPTANCE_A6_A8.md)
- Batch 18-31 验收历史：[archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md](archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md)
- A6 已下线移动入口：[archive/history/MOBILE_ACCESS_A6.md](archive/history/MOBILE_ACCESS_A6.md)
- A8 设计全文：[archive/design/DESIGN_A8_FULL.md](archive/design/DESIGN_A8_FULL.md)
- A8 代码说明全文：[archive/audit/CODE_README_A8.md](archive/audit/CODE_README_A8.md)

## A9 交接块

**完成项：** 基线已冻结；活动文档收敛为 10 份；三轮独立最终 E2E 连续通过，每轮 151 张截图且 console/page error 为 0；六档 Web 矩阵、来源健康四态、A2/A4 回归、异常恢复、一次性双 Reviewer、全部评审修复、完整回归、链接/路径、安全、端口和 diff 收口均完成。三轮未发现产品缺陷，不新增代码修复；最终证据文档本地提交并 push，最终 SHA 由交付回报记录。

**未完成项：** 本批产品、文档和验证项无未完成。B01 未启动。

**风险：** 真实任务号受本地结果保留策略影响；外部 API 仍可能限流或字段漂移；答辩前需保留一个当前可读 completed/partial 任务和离线 demo 兜底。

**下一批前提：** 本批所有门禁通过并 push 后，等待用户明确批准启动 B01。
