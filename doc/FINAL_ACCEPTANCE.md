# 最终验收记录

**当前产品基线：** Batch 32 + A2 方向待办 v2 + A3 质量修复 + A4 引用与窄窗口工作流 + A7 总验收修复 + A8 Web-only 与来源健康
**当前验收批次：** A9 文档收敛与最终 Web 验收（完成）
**更新时间：** 2026-12-14

本文件只保留当前 Web-only 最终验收事实、固定入口、有效任务号、浏览器矩阵、证据入口和限制。A6-A8 详细过程见 [A6-A8 归档](archive/history/FINAL_ACCEPTANCE_A6_A8.md)，Batch 18-31 历史见 [批次验收历史](archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md)。

## 1. 固定入口与身份

正式入口：

```text
http://127.0.0.1:8000
```

```powershell
cd "code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

必须同时满足：

- `/api/health` 返回 `status=ok`、`service=wenmai-api`、`runtime=production`、`version=batch-32`。
- 只监听 `127.0.0.1:8000`；5173 与 8043 不监听。
- 页面、`/api`、通用 health、capabilities、SPA 深链和静态资源由同一服务提供。
- 活动来源固定为 Crossref、OpenAlex、arXiv。
- Semantic Scholar 只允许历史结果只读展示，不进入新检索或重试。

## 2. Web-only 产品边界

- 不提供 `-Lan`、内网 URL、二维码、`qrcode` 依赖、`/mobile` 页面或入口。
- 不宣传手机部署、局域网访问或云端公网方案。
- 390x844 只用于窄窗口响应式 Web 验收，不是独立移动端产品。
- 顶部操作图标必须有可见 SVG、tooltip 和可访问名称。
- 通用 health、capabilities、SPA 深链和静态 404 契约必须保留。

## 3. 必须通过的浏览器矩阵

正式 8000 六档视口：

| 视口 | 六视图 | 高级设置 | 论文详情 | 方向待办 | 页面横向溢出 |
|---|---|---|---|---|---|
| `1440x900` | 6/6 | 1/1 | 1/1 | 1/1 | 0 |
| `1280x800` | 6/6 | 1/1 | 1/1 | 1/1 | 0 |
| `1160x800` | 6/6 | 1/1 | 1/1 | 1/1 | 0 |
| `1024x768` | 6/6 | 1/1 | 1/1 | 1/1 | 0 |
| `935x900` | 6/6 | 1/1 | 1/1 | 1/1 | 0 |
| `390x844` | 6/6 | 1/1 | 1/1 | 1/1 | 0 |

每档至少检查：

- sticky 标题不遮挡结果标题或运行中任务标题。
- 顶部按钮均有可见图标、tooltip 和无障碍名称。
- 六视图、详情抽屉、待办和高级设置无横向溢出、文字裁切或控件重叠。
- 可见触控目标在当前位置不小于 40px。
- 结果 Tab 保持单行，只在自身容器横向滚动。
- console error 为 0；故意失败注入只允许精确列出的预期资源日志。

## 4. 来源健康四状态

全成功、部分失败、质量过滤和空结果必须使用同一视图模型。

| 状态 | 语义 | 颜色 | 必须显示 |
|---|---|---|---|
| 成功 | 来源完成且有质量保留记录 | 绿 | 抓取、保留、过滤、去重贡献 |
| 空结果 | 来源成功但无记录 | 琥珀 | 0 条与空结果说明 |
| 失败 | 网络、限流、超时或其他结构化失败 | 珊瑚 | 错误层级、可重试性和恢复路径 |
| 质量过滤 | 来源成功但记录被质量门过滤 | 蓝 | 过滤原因和过滤计数 |

检查要求：

- 图表使用单行“质量保留 + 质量过滤”堆叠条。
- 列表、图表、tooltip、表格替代、概览和 CSV 使用同一计数。
- 质量过滤计数不得被读成“空结果”。
- 数值标签不拦截 tooltip 悬停。
- 历史 `semantic_scholar` 仅显示“已停用来源（历史记录）”。

## 5. A4 回归

- 论文选择与当前 job 绑定；空选择禁用 BibTeX。
- BibTeX 只输出真实字段，citekey 稳定合法，TeX 特殊字符正确转义。
- GB/T 7714-2015 单篇以 `[1]` 开头，缺失字段不推测。
- Clipboard API 成功、失败和 textarea 回退均有中文 live 状态。
- 768px 以下 observer 可用时从 20 篇继续加载到至少 21 篇。
- 无 `IntersectionObserver` 时保留“加载更多”手动降级。
- 下拉刷新失败保留旧论文、筛选和当前内容；刷新中重复触发不产生第二请求。
- 刷新只读取当前 job 结果，不请求学术 API。

## 6. A9 最终验证

### 三轮独立浏览器 E2E（最终结论）

2026-12-14 使用 Microsoft Edge 从全新浏览器上下文、独立本地存储和独立任务，连续完成三轮完整 Web E2E。三轮全部通过，无未预期 console error、page error 或产品缺陷，阶段 A 最终 Web 验收判定通过。

| 轮次 | 开始时间 | demo 任务 | 真实三源任务 | 真实结果 | 最近查询任务 | 截图 | 结论 |
|---|---|---|---|---|---|---:|---|
| Run 1 | 20:11:16 +08:00 | `13347f20ce9c459ab624455fc6ee48f9` | `88a5185501de4115a9e9deaed02bc318` | completed，48 篇 | `a5bafce4fdac4326a76405754ad39d0b` | 151 | 通过 |
| Run 2 | 20:19:34 +08:00 | `e78d881620ee4157ad7a1f065036fab7` | `7181f143f5494efe92c3cbb373de50a7` | completed，48 篇 | `0c289f8b2004486cb44f25df5e089f02` | 151 | 通过 |
| Run 3 | 20:29:07 +08:00 | `a11c8aafde3c45bc9ec7506e3a7c8787` | `0a61bcb2cebf4ffb95b80f5c62d2905d` | completed，48 篇 | `004dae1f9d924c99baf6892f1a64601c` | 151 | 通过 |

每轮真实检索均使用 `software testing`、2021–2026、Crossref/OpenAlex/arXiv 各 20 条；三次均为三源 success，没有把缓存或离线 fixture 写成在线成功。

每轮共同覆盖：

- 首页、刷新、SPA 深链、导航、API 状态、API 文档、最近查询、新建检索、tooltip、skip link 与键盘焦点。
- 空主题、年份边界与倒序、三源全选/全不选、每源 1–1000 边界、总超时、强制刷新和低质量记录高级设置。
- 六视图交互、趋势 tooltip 与年度表、关键词节点详情与分页、引用节点/边/表格、选题证据展开、代表论文、加入待办、方向筛选和范围清除。
- 论文搜索、年份/来源/被引/完整度筛选、四种排序、单篇选择、本页全选、清空、BibTeX 内容与唯一 citekey、DOI 与 arXiv 字段、详情抽屉、外部 DOI、GB/T 复制、Escape 和焦点恢复。
- 待办 v2 的去重、刷新持久化、三态切换、搜索、两种排序、Markdown 导出、5 秒撤销、清空确认、空态路由、失效任务降级、方向键/Enter/Escape、焦点循环、背景 inert 和滚动锁。
- 趋势、关键词、引用、选题和来源健康当前数据 CSV，以及 Markdown/CSV 报告下载内容抽查；分享链接在新标签恢复 job/view/direction。
- `1440x900`、`1160x800`、`1024x768`、`768x1024`、`390x844` 响应式检查；既有矩阵同时覆盖 `1280x800`、`935x900`。横向溢出、文字裁切、控件重叠、小于 40px 触控目标和 sticky 遮挡均为 0。
- 8043 隔离异常覆盖 network_restricted、单源 429、全源限流、空结果、超时、取消和静态 404；全源限流显示“上游限流”，未显示通用“检索失败”。每轮结束后关闭 8043，仅保留 8000。

每轮浏览器脚本记录的控制台错误均为 0。当前持久化真实结果没有自引用边，因此自环仅在每轮用克隆真实结果的隔离 route fixture 验证可见 SVG、图例和表格“引用自身（自环）”；该注入在报告中明确标为合成 UI 用例，不冒充上游结果。

三轮证据：

```text
C:\Users\JJ\Documents\Codex\2026-12-14\api-14\outputs\wenmai-final-e2e\run1\
C:\Users\JJ\Documents\Codex\2026-12-14\api-14\outputs\wenmai-final-e2e\run2\
C:\Users\JJ\Documents\Codex\2026-12-14\api-14\outputs\wenmai-final-e2e\run3\
```

每轮目录中的 `round-summary.json` 是轮次汇总入口；`matrix/`、`source-health/`、`a4/`、`todos/`、`live/`、`gap/`、`acceptance-retry/` 和 `error-paths/` 分别保存脚本报告与截图。

以下为 A9 文档收敛阶段的既有单轮专项记录，保留用于追溯；最终结论以上述连续三轮 E2E 为准。

正式 8000 六档矩阵使用 demo 任务：

```text
c83d26c163e44adbb36921e120860d2a
```

| 检查 | A9 结果 |
|---|---|
| 矩阵条目 | 66 项通过 |
| 截图 | 59 张唯一 PNG |
| console error | 0 |
| 横向溢出、裁切、重叠、小于 40px | 0 |
| 六档 sticky overlap | 0 |
| Web-only 表面 | 3 个顶部操作均有图标、tooltip、名称；移动入口 0 |
| `/mobile` | 仅通用 SPA fallback，无移动自检页面 |
| 分享/报告 | Markdown 6080 字符、CSV 5600 字符；分享 URL 回环通过 |

来源健康四态：

| 状态 | 任务 | 结果 |
|---|---|---|
| 成功 | demo `26e9db818f9540788aede59ec5fb4be0` | 三源成功 |
| 空结果 | `7de29614775c47c9a14d59fe668c4c3b` | arXiv empty，空态文案可见 |
| 部分失败 | `8a279d0f212449ffb49791661042c735` | OpenAlex 上游限流 |
| 质量过滤 | `014d80b4084f4ca5a45481c93adb029d` | Crossref 保留 10、过滤 10 |

四态在 `1440x900`、`935x900` 完成 8 项检查、16 张截图，console error 0。图例固定为“成功 / 空结果 / 失败 / 质量过滤”，tooltip 悬停可用，概览与图表计数一致。

A4 使用 `e101af87d25f488bb564e64e5cf41da0`，公开论文 29 篇：

- BibTeX 20 entries、20 个唯一 key、5544 bytes。
- GB/T 引用以 `[1]` 开头，真实 DOI 与类型降级通过。
- observer 加载 `20 -> 29`，无 observer 手动降级 `20 -> 29`。
- 下拉刷新失败保留 29 篇，重复触发锁生效。
- 390px 详情和待办均为 390px，无冲突，console error 0。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a2740f-f5e1-7c23-8d39-7a6631ccff83\a9-final-production-matrix\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a2740f-f5e1-7c23-8d39-7a6631ccff83\a9-final-production-source-health\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a2740f-f5e1-7c23-8d39-7a6631ccff83\a9-final-production-a4\
```

### 一次性 Reviewer

| Reviewer | 范围 | Critical | Important | Minor | 结论 |
|---|---|---:|---:|---:|---|
| A | 代码、来源健康、Web-only、安全与冗余 | 0 | 1 | 4 | 全部修复 |
| B | 文档事实、链接/索引、浏览器与入口 | 0 | 1 | 2 | 全部修复 |

- Reviewer A 的过滤 tooltip 假阳性已改为定位 Crossref 过滤柱；最终两档均实际悬停 Crossref 并包含 `质量过滤 10`、`占位题名 10`。
- Reviewer B 的 Git/批次安全规则缺失已补回 `AGENT.md`；重复 A8 验收块和归档“当前流程”歧义已删除或改写。
- 未开启第三 Reviewer。

### 最终自动化

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 597 passed，1 个既有 Starlette/httpx 警告 | 30.15 s |
| `npm test` | 105 passed，0 failed | 1.57 s |
| `npm run typecheck` | exit 0 | 0.72 s |
| `npm run build` | exit 0，2929 modules | 1.35 s |
| `python -m compileall src web app.py` | exit 0 | 1.00 s（与 pyflakes/vulture 合并命令） |
| `python -m pyflakes src web app.py` | exit 0 | 1.00 s（与 compileall/vulture 合并命令） |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出 | 1.00 s（与 compileall/pyflakes 合并命令） |
| `git diff --check` | exit 0 | 0.15 s |
| Markdown 相对链接与活动当前路径 | 失效 0 | — |
| 活跃 Markdown | 10 份；README 148 行；DOC_INDEX 51 行 | — |
| 生产 Web-only 禁用项 | `-Lan`、QR、诊断入口、移动导航匹配 0 | — |
| 安全/生成文件 | 284 个跟踪文件，敏感或生成文件匹配 0 | — |
| 正式入口 | 仅 `127.0.0.1:8000`；health 身份正确；三活动源 | — |
| SPA / `/mobile` | 均为通用 Web fallback；无自检页 | — |

浏览器最终耗时：六档矩阵 41.08 s，来源健康四态 9.10 s，A4 8.67 s。

## 7. 已知限制

- 外部学术 API 仍受网络策略、限流、字段漂移和本地保留策略影响。
- 真实任务号只在本地结果保留期内可读取。
- 8043 异常路径由假 fetcher 触发，不代表真实上游当次状态。
- 结果公开窗口限制论文、关键词、引用、作者、期刊和图规模。
- 任务执行器仍是单进程线程池，多进程部署需要共享队列和跨进程锁。
- 方向待办只在当前浏览器保存，不跨设备同步。
- 下拉刷新只重读当前任务快照，不重新检索。
- GB/T 引用受统一 Paper 字段限制，缺少卷期页和出版社时不生成占位。
- BibTeX 选择不持久化，切换 job 或离开论文视图后不保证恢复。
- 正式服务只绑定回环地址，不提供跨设备访问。

## 8. 历史入口

- [A6-A8 详细验收](archive/history/FINAL_ACCEPTANCE_A6_A8.md)
- [Batch 18-31 验收历史](archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md)
- [A5-A8 项目状态原文](archive/history/PROJECT_STATUS_A5_A8.md)
- [A6 已下线移动入口](archive/history/MOBILE_ACCESS_A6.md)
