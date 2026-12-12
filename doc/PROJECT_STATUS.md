# 项目当前状态

**更新时间：** 2026-12-12

## 当前阶段

Batch 1-28 的开发、代码审计、全量测试、单端口生产运行、浏览器响应式验收和真实四源小样本验收已完成。Batch 28 增加新兴/交叉/基础方向推荐、相关论文解释、证据展开和论文范围筛选。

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
11. 1440×900、1280×800、1160×800、1024×768、768×1024、390×844 六视图矩阵与 36 项布局检查；
12. 前端 51 项契约、后端 640 项测试、TypeScript、生产构建、compileall、pyflakes 和 diff 检查；
13. 假 fetcher 验收端口与 `runtime=acceptance` 身份硬隔离，正式入口精确校验 `batch-28/production`；
14. `/api/capabilities.sources` 返回四源实际执行器，429 统一为 `rate_limited`；
15. `doc/CODE_AUDIT.md` 与完整删除项/legacy 保留/后续建议记录。
16. FastAPI 8000 同时服务 React 构建产物与 `/api`，根路径、SPA 深链和静态资源均通过 200 检查；
17. `start.ps1` 默认自动构建过期前端并只启动单端口生产服务，Vite 5173 改为显式 `-Dev`；
18. 部分来源完成、上游限流和终态检索失败使用互斥状态文案。
19. OpenAlex `OPENALEX_MAILTO`/稳定 User-Agent、S2 Key 状态、匿名 20 条建议和 429 抖动重试；
20. 四源 250ms 错峰启动、部分成功 `partial`、全限流任务级 `rate_limited`、来源健康配置提示。
21. 三类方向推荐与稳定相关论文排序；方向证据、代表/相关论文、匹配理由和 DOI 已接入结果 JSON 与 React 方向发现页。
22. 方向可一键收敛到论文视图；桌面、1160/1024 与 390px 布局矩阵和真实小样本验证通过。

## 当前交付状态

- 前端包版本：`0.28.0`
- FastAPI 健康版本：`batch-28`
- React 生产构建输出：`code/web/static/dist/`，构建产物不提交
- 浏览器验收入口：`frontend/scripts/batch23-acceptance.mjs`
- 假 fetcher 服务：`scripts/batch23_acceptance_server.py`
- 真实检索报告：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28-live\live-search-report.json`
- 唯一正式入口：`http://127.0.0.1:8000`
- Batch 28 方向证据：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28\`
- Batch 28 真实检索证据：`C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28-live\`
- 工作树在文档收尾提交后保持干净，尚未 `git push`

## 真实联网状态

Batch 28 通过正式单端口 8000 检索 `software testing`：Crossref、OpenAlex、arXiv 各成功 5 条；Semantic Scholar 返回 429 `rate_limited`；任务 `partial`，14 篇去重论文，页面显示部分完成、上游限流和重试失败来源。真实结果生成 6 个方向，覆盖三类，相关论文 25 条。

Python 默认系统代理路径导致 OpenAlex 返回 `429 Retry-After=40902`；设置 `NO_PROXY` 后 OpenAlex 返回 200。S2 直连与代理路径均返回 429，且没有 `Retry-After`。没有伪报全源成功。

## 已知限制

1. 真实 API 的大样本分页、断网和字段漂移仍需继续复验；Batch 28 小样本已通过正式执行器路径。
2. 任务执行器是单进程线程池，多实例部署需要共享队列和跨进程锁。
3. 请求中的 Semantic Scholar Key 不落盘；服务重启后的手工重试需继续通过 `S2_API_KEY` 提供。
4. Streamlit 与 Plotly 仍作为 legacy 入口保留，尚未下线依赖和旧测试。
5. `Author.aliases` 未做跨来源自动归并，继续以保守疑似链接表达。
6. 大规模真实语料实验和三个研究方向的最终数据采集仍需外部网络环境。

## 下一步

1. 在更多研究方向和更大样本上复验真实四源分页、限流和字段漂移；
2. 如需交付前复审，由总调度员另行决定，不在 Batch 28 自动创建 Reviewer；
3. 提交后由总调度员决定何时执行 `git push`。

## 交接入口

- 最终验收记录：`doc/FINAL_ACCEPTANCE.md`
- 批次状态：`doc/BATCH_STATUS.md`
- 代码审计：`doc/CODE_AUDIT.md`
- 产品定义：`PRODUCT.md`
- 设计系统：`DESIGN.md`
- 运行说明：`README.md`、`code/README.md`
