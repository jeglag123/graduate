# 项目当前状态

**更新时间：** 2026-12-12

## 当前阶段

Batch 1-23 的开发、代码审计、全量测试和浏览器矩阵已完成。实现提交为 `007c9fa`；最终两个审查智能体由总调度员在 Batch 23 收尾后统一创建，不在本分支提前启动。

## 已完成

1. Crossref、OpenAlex、Semantic Scholar、arXiv 四源 Adapter、缓存、重试和年份过滤；
2. 统一模型、归一化、保守去重、作者/期刊对齐和多来源作者补全；
3. 论文质量门、质量报告、来源耗时和可重试状态；
4. 年度趋势、关键词、共现图、引用网络和可解释选题线索；
5. FastAPI 后台任务、逐源进度、取消、超时、启动恢复、任务保留和报告；
6. 失败来源手工重试、父任务快照复用、成功结果合并和结构化 409；
7. React 检索、概览、趋势、关键词、引用、选题、论文和详情抽屉；
8. 分享链接恢复 `job/view`、最近查询、当前数据 CSV 和低质量记录开关；
9. 确定性 d3-force 网络、Recharts 图表、键盘/ARIA 和 40px 触控目标；
10. 六类视图 ID、任务状态、工作区错误、论文元数据/集合和网络布局拆分；
11. 1440×900、768×1024、390×844 全页面滚动 DOM 检查与 35 次截图断言；
12. 前端 32 项契约、后端 585 项测试、TypeScript、生产构建、compileall、pyflakes 和 diff 检查；
13. `doc/CODE_AUDIT.md` 与完整删除项/legacy 保留/后续建议记录。

## 当前交付状态

- 前端包版本：`0.23.0`
- FastAPI 健康版本：`batch-23`
- React 生产构建输出：`code/web/static/dist/`，构建产物不提交
- 浏览器验收入口：`frontend/scripts/batch23-acceptance.mjs`
- 假 fetcher 服务：`scripts/batch23_acceptance_server.py`
- 机器可读报告：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a2691f-4e61-7881-aafc-2484fd0be035\batch23\acceptance-report.json`
- 工作树在文档收尾提交后保持干净，尚未 `git push`

## 真实联网状态

当前执行环境仍可能限制外部学术 API。真实 Crossref 小样本曾返回 `WinError 10013`，系统将其归一化为 `network_restricted`，没有把失败伪报为成功。

Batch 23 的失败恢复和候选结果合并证据来自注入假 fetcher、本地 fixture 和浏览器/API 自动化，不等同于真实 Crossref、OpenAlex、Semantic Scholar、arXiv 联调。

## 已知限制

1. 真实 API 的限流、断网、分页和字段漂移仍需在非受限网络复验。
2. 任务执行器是单进程线程池，多实例部署需要共享队列和跨进程锁。
3. 请求中的 Semantic Scholar Key 不落盘；服务重启后的手工重试需继续通过 `S2_API_KEY` 提供。
4. Streamlit 与 Plotly 仍作为 legacy 入口保留，尚未下线依赖和旧测试。
5. `Author.aliases` 未做跨来源自动归并，继续以保守疑似链接表达。
6. 大规模真实语料实验和三个研究方向的最终数据采集仍需外部网络环境。

## 下一步

1. 总调度员统一启动代码/数据审查和端到端视觉验收两个审查智能体；
2. 汇总 Critical/Important 发现并统一修复，完成最终回归；
3. 在具备外部网络权限的环境复验四源真实 API；
4. 全部完成后由总调度员执行一次 `git push`。

## 交接入口

- 最终验收记录：`doc/FINAL_ACCEPTANCE.md`
- 批次状态：`doc/BATCH_STATUS.md`
- 代码审计：`doc/CODE_AUDIT.md`
- 产品定义：`PRODUCT.md`
- 设计系统：`DESIGN.md`
- 运行说明：`README.md`、`code/README.md`
