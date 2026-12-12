# 项目当前状态

**更新时间：** 2026-12-13

## 当前阶段

Batch 1-30 的开发、代码审计、全量测试、单端口生产运行、浏览器响应式验收和真实三源小样本验收已完成。

Batch 30 的活动检索范围仍固定为 Crossref、OpenAlex、arXiv。Semantic Scholar 适配器、专属测试、请求字段、能力配置、搜索选项和默认 demo 记录均已移除；旧任务中的该来源只保留历史展示兼容。

## 已完成

1. Crossref、OpenAlex、arXiv 三源 Adapter、缓存、重试、年份过滤和绝对 deadline；
2. 统一模型、归一化、保守去重、作者/期刊对齐和多来源作者补全；
3. 论文质量门、质量报告、来源耗时、结构化错误和可重试状态；
4. 年度趋势、关键词、共现图、引用网络和可解释选题线索；
5. FastAPI 后台任务、逐源进度、取消、超时、启动恢复、任务保留和报告；
6. 失败活动来源手工重试、父任务快照复用、成功结果合并和结构化 409；
7. React 检索、概览、趋势、关键词、引用、选题、论文和详情抽屉；
8. 分享链接恢复 `job/view`、最近查询、当前数据 CSV 和低质量记录开关；
9. 确定性 `d3-force` 网络、Recharts 图表、键盘/ARIA 和 40px 触控目标；
10. 六类视图 ID、任务状态、工作区错误、论文元数据/集合和网络布局拆分；
11. 1440×900、1280×800、1160×800、1024×768、768×1024、390×844 六视图矩阵；
12. 三源 form、来源健康、状态图表、CSV/报告和重试路径保持同一活动来源口径；
13. 历史 `semantic_scholar` 通过 `retired=true` 显示为“已停用来源（历史记录）”，不进入新检索或重试；
14. `/api/capabilities.sources` 只返回三源；OpenAlex mailto 礼貌池和稳定 User-Agent 保留；
15. FastAPI 8000 同时服务 React 构建产物与 `/api`，`start.ps1` 严格要求 runtime 存在且为 `production`、版本精确为 `batch-30`；
16. 三类方向推荐、相关论文理由、代表论文和论文范围跳转继续可用。
17. 公开 500 篇窗口重算 venue 平均被引、移除空方向卡片，并只统计代表论文之间的引用边；
18. 单来源绝对 deadline 保留其他成功结果；缺失静态资源返回 404；重试快照已去除完整 raw 数据；
19. 重试完成后的来源健康与 CSV 使用合并来源，并显示本次重试范围。

## 当前交付状态

- 前端包版本：`0.30.0`
- FastAPI 健康版本：`batch-30`
- 正式入口：`http://127.0.0.1:8000`
- 正式后端 PID：`32732`
- 5173 与 8043 未监听
- 完整 pytest：575 passed，1 个既有 Starlette/httpx 警告
- 前端契约：55 passed
- typecheck、build、compileall、diff check：通过
- 工作树在文档收尾提交后保持干净，尚未 `git push`

## 真实联网状态

Batch 30 通过正式单端口 8000 检索 `software testing`，2021-2026，每源 5 条，任务 `f89cef8ed525487aa792eca678d9353d`：

| 来源 | 状态 | 抓取 | 耗时 |
|---|---|---:|---:|
| Crossref | success | 5 | 1.746 ms |
| OpenAlex | success | 5 | 3.559 ms |
| arXiv | success | 5 | 1.364 ms |

- 任务 `completed`，15 条记录去重为 14 篇；
- 页面、任务 JSON 和能力接口不再出现 Semantic Scholar 行或对应 429；
- 方向 6 个，覆盖 `emerging`、`bridging`、`foundational`，相关论文 25 条；
- 六档视口 × 六视图通过，来源健康固定三行；390px 无页面横向溢出。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-live\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-retry\
```

## 已知限制

1. 真实 API 的大样本分页、断网和字段漂移仍需继续复验；本批小样本已通过正式执行器路径。
2. 任务执行器是单进程线程池，多实例部署需要共享队列和跨进程锁。
3. Streamlit 与 Plotly 仍作为 legacy 入口保留，尚未下线依赖和旧测试。
4. `Author.aliases` 未做跨来源自动归并，继续以保守疑似链接表达。
5. 大规模真实语料实验和三个研究方向的最终数据采集仍需外部网络环境。

## 下一步

1. 继续验证更大样本和更多年份范围的三源分页、限流与字段漂移；
2. 若后续继续移除 legacy，可单独立项删除 Streamlit/Plotly 依赖和旧测试；
3. 提交后由总调度员决定何时执行 `git push`。

## 交接入口

- 最终验收记录：`doc/FINAL_ACCEPTANCE.md`
- 批次状态：`doc/BATCH_STATUS.md`
- 代码审计：`doc/CODE_AUDIT.md`
- 产品定义：`PRODUCT.md`
- 设计系统：`DESIGN.md`
- 运行说明：`README.md`、`code/README.md`
