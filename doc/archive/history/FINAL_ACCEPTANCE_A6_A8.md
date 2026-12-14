# 最终验收记录（A6-A8 归档快照）

> 归档说明：本文件保留 A9 压缩前的 A6-A8 验收过程、旧移动入口记录和重复边界，仅用于历史审计。当前 Web-only 最终验收入口以 `doc/FINAL_ACCEPTANCE.md` 为准。

**当前产品验收基线：** Batch 32 + A2 方向待办升级 + A3 质量修复 + A4 引用导出与响应式 Web 工作流 + A7 总验收修复 + A8 Web-only 收敛与来源健康重构

**当前文档批次：** A8 Web-only 收敛、截图缺陷修复与来源健康重构

**更新日期：** 2026-12-14

## 1. 适用范围

本文件只保留当前产品最终验收事实、固定入口、有效任务号、真实检索、浏览器矩阵、异常路径和证据边界。A4 已补充批量 BibTeX、GB/T 7714 复制和响应式触控工作流；A8 将产品收敛为 Web-only，并重建来源健康单一视图模型。早期 Batch 18-31 过程见 [最终验收历史](FINAL_ACCEPTANCE_BATCH_HISTORY.md)。

## 2. 固定入口与身份

正式入口：

```text
http://127.0.0.1:8000
```

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

- `/api/health` 返回 `status=ok`、`service=wenmai-api`、`version=batch-32`、`runtime=production`。
- 正式交付只使用 FastAPI 8000；5173 只用于显式 Vite 热更新，8043 只用于假 fetcher 验收。
- 活动来源固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 只保留旧结果只读兼容。

## 2A. A8 Web-only 与来源健康

A8 在保留 B0 `thesis/` 骨架提交 `4f32c26` 的前提下重新开启阶段 A，只处理 Web-only 收敛、两张截图暴露的界面缺陷、来源健康结构和验收；B01 保持暂停，未修改 `thesis/`，未启动 A9 或最终 Reviewer，未 push。

### 移动部署入口下线

- `start.ps1` 删除 `-Lan`，固定由 Uvicorn 监听 `127.0.0.1:8000`。
- 删除内网 IPv4/URL 打印、二维码生成、`scripts/mobile-access.ps1`、`scripts/generate_qr.py` 和 `qrcode[pil]` 依赖。
- 删除 React `/mobile` 诊断页面、侧栏/顶部入口、A6 浏览器脚本与 A6 专项测试。
- 保留通用 `/api/health`、`/api/capabilities`、SPA 深链、静态资源和响应式 Web 契约；`test_a6_contracts.py` 转为 `test_web_health_contracts.py`。
- `doc/MOBILE_ACCESS.md` 移至 [A6 历史说明](MOBILE_ACCESS_A6.md)，文首标注入口已下线，其他历史结论未改写。

### 截图缺陷修复

- sticky 标题遮挡：改前在 1440 宽度执行标题定位时与 65px 顶栏重叠 65px，在 935 宽度与 122px 顶栏重叠 121px。结果与任务标题新增 `app-focus-heading` 滚动净空，改后六档遮挡均为 0。
- 空白工具栏图标：复现为 `/mobile` 自检入口的浅色手机轮廓；入口已随 Web-only 收敛删除。顶部剩余 API、待办和新建检索控件均有可见 SVG、tooltip、`aria-label` 和至少 40px 点击区。
- 来源健康语义：新增 `lib/sourceHealth.ts`，统一四状态色、图例、状态文案、抓取/保留/过滤/去重计数、错误层级、tooltip 和概览统计。
- 成功、空结果、失败、质量过滤分别使用绿、琥珀、珊瑚、蓝；质量过滤不再与空结果共用近似色。
- 图表改为每源单行堆叠：质量保留段按成功/空结果/失败着色，质量过滤段使用蓝色。数值标签设置 `pointer-events: none`，修复首次验收中标签拦截 tooltip 悬停的真实缺陷。
- 图表读数表和列表统一使用 `抓取 N · 保留 N · 过滤 N · 去重贡献 N`；部分失败汇总明确为 `2 个来源已完成 · 0 个空结果 · 1 个来源失败`。

### 浏览器验收

正式 `http://127.0.0.1:8000` 六档矩阵 demo 任务 `cb22ded5e6664e0e8000ea4c762855ab`：

| 检查 | 结果 |
|---|---|
| Web-only 表面 | `/mobile` 不再渲染自检页；0 个移动入口；3 个顶部操作均有名称、tooltip 和 SVG |
| 六档 × 六视图 | 36/36 通过 |
| 高级设置、详情、待办、Tab、sticky 标题 | 每档 5 项通过，共 30/30 |
| 截图与错误 | 59 张唯一 PNG，console error 0 |
| 布局 | 页面横向溢出、越界控件、文字裁切、控件/文本重叠均为 0 |
| 标题净空 | 1440/1280/1160/1024/935/390 六档 overlap 均为 0 |

来源健康专项使用离线 demo `08f05d3438f646928684573944dc9a48`、部分失败复用任务 `8a279d0f212449ffb49791661042c735` 和质量过滤明显复用任务 `014d80b4084f4ca5a45481c93adb029d`。三状态在 1440×900、935×900 下各完成 1 项检查，共 6/6；清理截图与 tooltip 截图共 12 张，console error 0。

| 状态 | 来源汇总 | 语义重点 |
|---|---|---|
| 全成功 | `3 个来源已完成 · 0 个空结果 · 0 个来源失败` | 三个来源各自显示抓取、保留、过滤和去重贡献 |
| 部分失败 | `2 个来源已完成 · 0 个空结果 · 1 个来源失败` | OpenAlex 徽标为“上游限流”，说明“稍后可重试；当前结果不包含该来源数据” |
| 质量过滤 | `3 个来源已完成 · 0 个空结果 · 0 个来源失败` | Crossref 单行显示绿色保留 10 + 蓝色过滤 10，并显示过滤原因“占位题名 10” |

### A8 自动化回归

| 命令或检查 | 结果 |
|---|---|
| `python -m pytest` | 592 passed，1 个既有 Starlette/httpx 警告，30.40 s |
| `npm test` | 102 passed，0 failed，1.77 s |
| `npm run typecheck` | exit 0，0.57 s |
| `python -m compileall src web app.py` | exit 0，0.12 s |
| `python -m pyflakes src web app.py` | exit 0，0.49 s |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出，0.31 s |
| `npm run build` | exit 0，2929 modules |
| `npm run acceptance:a8` | 六档矩阵 59 PNG，console error 0 |
| `npm run acceptance:a8-source-health` | 三状态 × 两档 12 PNG，console error 0 |

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a273ed-359d-7eb1-9379-0e209f9492d9\a8-matrix\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a273ed-359d-7eb1-9379-0e209f9492d9\a8-source-health\
```

本批未重新发起外部检索；部分失败和质量过滤截图明确来自复用任务，全成功截图明确来自离线 demo。正式 8000 仍只监听回环地址。

## 2B. A7 阶段 A 总验收

A7 在 A6 提交 `62a928e` 上执行，只修复总验收发现的问题，不新增产品能力、不修改归档历史、不恢复 Semantic Scholar、不启动 B0。

### A7 修复

A4 专项在 `390x844` 发现“打开方向待办”按钮实际为 `36x40px`。新增失败优先的 `mobile direction todo entry reserves a 40px touch target` 前端契约后，将移动顶部按钮改为 `min-w-10`；A7 统一审查又补齐了稳定 `data-testid` 定位。

两轮只读 Reviewer 无 Critical，提出 6 个 Important，均已修复：

1. 验收器曾把 `39.6px` 四舍五入为 `40px`；现使用原始 DOM 尺寸判断，并新增 `39.6px` 必须失败的单测。
2. 焦点验收曾只覆盖 Tab 控件自身；现对 6 个高级设置页和 36 个“视口 × 视图”页执行连续 Tab 序列，检查隐藏/inert、正 `tabindex` 和 DOM 顺序，共 42 组通过。
3. 裁切/重叠检查过窄；现覆盖纵向 `hidden/clip`、普通文本和控件、网络节点真实命中圆，并对滚动后的 sticky/fixed 受控遮挡单独处理。扫描发现方向卡片证据摘要被 `line-clamp-3` 截断，已移除以显示完整正文。
4. `ApiTimeoutError` 曾退化到 `job_failed`；现映射为来源 `timed_out` / `api_timeout`，全源超时为任务级 `timed_out`。
5. OpenAlex transport 异常曾丢失 `WinError/restricted` 标记；现保留分类原因，同时在 Adapter 边界和任务边界双层脱敏 mailto。
6. 混合全源失败曾只要包含网络受限就显示网络错误；现在只有全部失败来源类别一致时才使用该类别，否则保留逐源码并返回中性 `job_failed`。

同时修复 7 个 Minor：方向待办精确定位、重复截图文件名、精确限定两条预期 503 端点、活动白名单数量措辞、报告/CSV 实际下载与分享回环、A6 旧证据标注、A6 默认输出改为被忽略的中性目录。

修改文件：

- `code/src/apis/openalex.py`
- `code/web/job_runner.py`
- `code/web/jobs.py`
- `code/tests/test_web_jobs.py`
- `code/frontend/src/components/layout/AppShell.tsx`
- `code/frontend/src/features/topics/DirectionCard.tsx`
- `code/frontend/tests/ui-contracts.test.mjs`
- `code/frontend/tests/acceptance-checks.test.mjs`
- `code/frontend/scripts/acceptanceChecks.mjs`
- `code/frontend/scripts/batch26-single-port-acceptance.mjs`
- `code/frontend/scripts/a4-acceptance.mjs`
- `code/frontend/scripts/a6-mobile-acceptance.mjs`

### 真实检索

普通请求任务 `9568c9d8e18c4f3d8e32650425a36bbe` 为缓存命中参考，`force_refresh=false`，不作为本批真实上游完成结论。

| 字段 | 父任务 | 一次失败来源重试子任务 |
|---|---|---|
| 任务号 | `8a279d0f212449ffb49791661042c735` | `86f4eefe72264b5a9b739e33017782c2` |
| 参数 | `software testing`，2021–2026，每源 20，`force_refresh=true` | 父任务失败来源 OpenAlex |
| 首次/最终状态 | `partial` | `partial` |
| Crossref | success，20 / 保留 10 / 去重贡献 10 | 父快照保留 |
| OpenAlex | failed `rate_limited`，0 | failed `rate_limited`，0 |
| arXiv | success，20 / 保留 20 / 去重贡献 20 | 父快照保留 |
| 合并抓取 / 保留 / 去重 | 40 / 30 / 30 | 40 / 30 / 30 |
| 方向 / 相关论文 | 6 / 30 | 6 / 30 |

本批只重试一次；OpenAlex 重试仍为 429。最终结论保持 `partial`，不伪报三源完成。父任务和重试子任务的真实页面均显示“部分来源完成”“上游限流，稍后可重试”，浏览器 console error 0。

### 浏览器矩阵

重启到本批最终源码后的正式 8000 离线 demo 任务 `b732985839b3487d8e30f00271918cff`：

| 检查组 | 结果 |
|---|---|
| 六档视口 × 六视图 | 36/36 通过 |
| 高级设置 | 6/6 通过 |
| 论文详情抽屉 | 6/6 通过，关闭首焦点、Tab 循环、Escape、焦点返回、背景 inert 和滚动锁通过 |
| 方向待办 v2 | 6/6 通过，搜索、排序、状态、Markdown 导出、操作项和移动边界通过 |
| Tab 焦点 | 6/6 通过，方向键、Home、唯一停靠点和 84×40px 下限通过 |
| 连续 Tab 序列 | 42/42 通过（36 视图 + 6 高级设置），最小序列 19 个停靠点 |
| 报告与分享 | Markdown 6080 字符、CSV 5600 字符实际下载；分享 URL 新页恢复通过 |
| 截图与错误 | 59 次采集、59 个唯一 PNG，console error 0 |
| 布局 | 原始尺寸小于 40px、横向溢出、越界、纵向/横向裁切、文本/命中区重叠均为 0 |

A2 待办专项 10 组检查、3 张截图、console error 0。A4 使用本批真实 `partial` 结果 `86f4eefe72264b5a9b739e33017782c2`：BibTeX 20 entries、20 个唯一 key、5393 bytes；移动 observer `20 → 30` 篇，手动降级 `20 → 30` 篇，下拉刷新失败保留 30 篇，详情与待办均 390px；4 张截图、console error 0。

`/mobile` 六档视口全部通过，每档完成连续 Tab 序列，关键触控目标均 ≥40px，页面无横向溢出、未命名控件或敏感文本；连同 `390x844` 健康/能力 503 与重试恢复共 8 张唯一截图。预期日志严格限定为 `/api/health`、`/api/capabilities` 各一条 503，其他 console error 0。

### 异常路径

隔离 8043 完成 7 类路径、7 张截图、console error 0：

| 路径 | 任务号 | 结果 |
|---|---|---|
| `network_restricted` | `c89e2c95d4454f44a5e92caa2ae69617` | failed，三源网络受限，阻止通用“检索失败”文案 |
| 单源 429 | 父 `64fcd679b43649de873612f2d8aa64a4`；子 `547395664488435782de452e76c01dc1` | 父 partial，OpenAlex rate_limited；子 completed，合并三源 success |
| 全部限流 | `1d03c3d8a1224d28bbad9c22dc17c3c2` | failed，三源 rate_limited，显示“上游限流” |
| 空结果 | `4643a72d03464cd889d260b55f71bd58` | completed，三源 empty，0 论文 |
| 超时 | `81855f35a7ff4e279f584a74255a81d8` | timed_out，来源 timed_out |
| 取消 | `98b4510513fa49aa86941d065aedcb31` | cancelled |
| 静态 404 | 无任务 | `/assets/*` 返回 JSON 404 `asset_not_found`；SPA 深链 200 |

8043 验收后已关闭。

### 入口、文档、安全与冗余

- 正式入口仅 `127.0.0.1:8000`；health 为 `wenmai-api / production / batch-32`；5173、8043 关闭。
- `-Lan` 实测 `0.0.0.0:8000`、LAN IP `192.168.1.49`、回环/LAN health 200、`/mobile` 200、二维码 773 bytes PNG；随后恢复默认回环。当前用户非管理员、WLAN 为 Public、`cloudflared` 不可用，因此防火墙、Private 网络、公网隧道和真实手机均未执行。
- 14 份活动 Markdown 文档与白名单一致；91 条本地链接、15 处图片引用失效 0；README 141 行；用户手册 14 张固定 PNG 哈希唯一。
- 未跟踪 `.env`、私钥、日志、缓存、二维码、node_modules 或构建资产，只跟踪 `web/static/dist/.gitkeep`；源码和构建资产无真实邮箱/Key；capabilities 只返回 mailto 布尔状态。
- Python pyflakes/vulture 无高置信未使用项；前端 119 个源文件中 118 个从入口可达，`vite-env.d.ts` 为环境声明。未发现需要在本批安全删除的生产模块。

### 统一审查

本批只在实现、文档和审查前自动化稳定后并行启动一次两名独立只读 Reviewer；二者均未修改代码，也未启动子 Reviewer。

| Reviewer | 范围 | 结论 | 发现 | 关闭情况 |
|---|---|---|---|---|
| A | 代码与数据边界 | With fixes；无 Critical | 3 Important、4 Minor | 全部修复 |
| B | 运行与交互 | With fixes；无 Critical | 3 Important、4 Minor | 全部修复 |

Reviewer A 的 3 Important 是 `ApiTimeoutError` 状态、OpenAlex 受限网络标记和混合全源失败分类；Reviewer B 的 3 Important 是 40px 原始尺寸、连续焦点顺序和全局裁切/重叠扫描。修复后未再启动第三 Reviewer；对应失败优先单测和浏览器断言已在最终回归中通过。

### A7 最终回归

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest -q` | 590 passed，1 个既有 Starlette/httpx 警告 | 31.49 s |
| `npm test` | 101 passed，0 failed | 2.01 s |
| `npm run typecheck` | exit 0 | 0.61 s |
| `npm run build` | exit 0，2930 modules；构建后无额外跟踪文件 | 1.03 s |
| `python -m compileall src web app.py scripts\generate_qr.py` | exit 0 | 0.12 s |
| `python -m pyflakes src web app.py scripts\generate_qr.py` | exit 0 | 0.54 s |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出 | 0.33 s |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示 | 0.10 s |
| `npm run acceptance:a3-final` | 60 项、59 个唯一 PNG、42 组 Tab 序列、console error 0 | 37.91 s |
| `npm run acceptance:a6` | 六档、8 个唯一 PNG、2 条精确预期 503、console error 0 | 7.78 s |
| `npm run acceptance:a4` | 4 张 PNG、console error 0 | 9.41 s |
| `npm run acceptance:a2-todos` | 10 组、3 张 PNG、console error 0 | 6.48 s |
| `npm run acceptance:a3-errors` | 7 类、7 张 PNG、console error 0 | 11.07 s |

### A7 证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a2739d-33aa-7e00-a4b7-9d0f6997cb1d\a7\
```

主要文件：

```text
live-refresh\a7-live-summary.json
post-restart-live-browser\live-partial-browser-report.json
post-restart-matrix\batch32-single-port-report.json
final-errors\a3-error-paths-report.json
post-restart-todos\a2-todo-report.json
post-restart-a4\a4-acceptance-report.json
post-restart-mobile\a6-mobile-report.json
mobile-lan-report.json
```

## 3. A3 真实检索

首次真实检索：

| 字段 | 值 |
|---|---|
| 父任务号 | `e101af87d25f488bb564e64e5cf41da0` |
| 主题与范围 | `software testing`，2021–2026 |
| 每源请求 | 20 |
| 首次状态 | `partial` |
| 抓取 / 质量保留 / 去重 | 40 / 30 / 29 |
| 方向 / 相关论文 | 5 / 25 |

首次逐源结果：

| 来源 | 状态 | 抓取 | 质量保留 | 过滤 | 耗时 |
|---|---|---:|---:|---:|---:|
| Crossref | success | 20 | 10 | 10 | 1908.298 ms |
| OpenAlex | success | 20 | 20 | 0 | 1999.988 ms |
| arXiv | failed：`rate_limited` | 0 | 0 | 0 | 664.781 ms |

首次实际受限来源只重试一次。arXiv 恢复成功，子任务：

| 字段 | 值 |
|---|---|
| 重试子任务号 | `7780d6e4db894ad0a50c99e77dc43df1` |
| 父任务号 | `e101af87d25f488bb564e64e5cf41da0` |
| 重试来源 | arXiv |
| 最终状态 | `completed` |
| 合并抓取 / 质量保留 / 去重 | 60 / 50 / 48 |
| 重复 | 1 篇，2.04% |
| 方向 / 相关论文 | 6 / 30 |

最终合并来源：

| 来源 | 最终状态 | 来源 | 抓取 | 质量保留 | 去重贡献 | 过滤 | 耗时 |
|---|---|---|---:|---:|---:|---:|---:|
| Crossref | success | 首次父任务 | 20 | 10 | 10 | 10 | 1908.298 ms |
| OpenAlex | success | 首次父任务 | 20 | 20 | 20 | 0 | 1999.988 ms |
| arXiv | success | 一次重试 | 20 | 20 | 20 | 0 | 917.171 ms |

不得把父任务首次 `partial` 记作三源首次全部成功；当前完整成功证据是父任务成功快照与 arXiv 子任务合并后的 `completed` 结果。

真实成功浏览器检查：

- 论文分页 `20 → 加载更多 40 → 页大小 50 后 48`。
- 方向 6 个，覆盖 `emerging`、`bridging`、`foundational`，相关论文 30 条。
- 方向卡片“筛选到论文”、当前方向范围和相对相关度排序可用。
- 方向待办、分享 URL `job + view=topics`、刷新恢复可用；报告 Markdown/CSV 控件在六视图可见，CSV 下载与失败重试实际通过。
- 截图和报告中的 `consoleErrors` 为 0。

## 4. A3 本体缺陷与修复

### A3-DEF-01 移动端品牌首页链接触控宽度不足

- 复现：在 `390×844` 执行既有浏览器验收，顶部“文脉”首页链接计算尺寸为 `28×40px`，低于 40px 触控目标。
- 根因：链接使用 `min-w-0`，在移动端按两字文本收缩；父级虽强调 40px 触控目标，但链接自身没有最小宽度。
- 修复：链接最小宽度改为 `min-w-10`，实际尺寸为 `40×40px`。
- 回归：新增前端契约 `mobile brand home link reserves a 40px touch target`；修复前失败，修复后通过。原 40 张异常/重试浏览器矩阵在该项修复后全部通过。
- 影响文件：`code/frontend/src/components/layout/AppShell.tsx`、`code/frontend/tests/ui-contracts.test.mjs`。

本批未发现其他需要修改生产代码的 A3 缺陷。验收脚本自身的草稿选择器和遮罩识别误报已修正，不属于产品缺陷。

## 5. A4 引用导出与移动端工作流

A4 专项使用 A3 既有 `partial` 结果 `e101af87d25f488bb564e64e5cf41da0`，公开论文 29 篇。该任务只验证当前已保存结果的导出、复制和移动端读取，不代表新的三源检索。

| 检查 | 实测结果 |
|---|---|
| 桌面选择与 BibTeX | `1440x900` 全选本页 20 篇，下载 `wenmai-selected-e101af87d25f488bb564e64e5cf41da0.bib`；20 条 entry、20 个唯一合法 citekey，5544 bytes |
| 选择边界 | 空选择按钮禁用；清空与键盘 Space 通过；选择状态与 job 绑定 |
| BibTeX 字段 | 只写真实作者、题名、年份、venue、DOI、arXiv；无 publisher/volume/number/pages 伪字段；花括号、换行和 TeX 特殊字符转义 |
| GB/T 7714 | 详情复制文本以 `[1]` 开头，期刊事例为 IEEE Transactions on Software Engineering, 2024 与真实 DOI；成功状态由 `aria-live` 提示 |
| 剪贴板降级 | Clipboard API 成功、权限失败后回退、回退命令拒绝失败三条契约通过 |
| 移动触底加载 | `390x844` 首屏 20 篇，`IntersectionObserver` 触底后 29 篇 |
| 无 observer 降级 | 删除 `IntersectionObserver` 后“加载更多 20 条”仍可见，点击后 20 → 29 篇 |
| 下拉刷新 | 损坏响应失败后 29 篇旧数据保留并提示失败；成功刷新显示“结果已刷新”；刷新中重复下拉未产生双请求 |
| 布局与可访问性 | 页面 `scrollWidth=390`，相关可见触控目标无小于 40px；详情抽屉和方向待办均为 390px，互不冲突 |
| 浏览器错误 | A4 专项 console error 0；既有 60 项响应式矩阵重跑，59 张截图，console error 0 |

A4 证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27351-6c86-7042-ad14-2abaad8945fd\a4\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27351-6c86-7042-ad14-2abaad8945fd\a4-regression\
```

A4 专项报告为 `a4-acceptance-report.json`，包含 4 张截图；响应式回归报告为 `batch32-single-port-report.json`，包含 59 张截图。

验收命令：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code\frontend"
$env:WENMAI_HEADLESS = "true"
$env:WENMAI_A4_JOB_ID = "<至少 21 篇公开论文的既有结果任务号>"
npm run acceptance:a4
```

## 6. A5 介绍与使用说明

A5 是文档交付批次，不改变产品功能、API、前端版本、活动来源或 A3/A4 产品验收结论。

| 交付 | 结果 |
|---|---|
| 根 `README.md` | 97 行；包含定位、能力、六视图、架构、三步启动、离线演示、手机/内网摘要、FAQ 和导航 |
| `doc/USER_GUIDE.md` | 12 个编号章节；启动、检索、六视图、论文/BibTeX/GB/T、待办 v2、导出分享、移动端与错误恢复顺序完整 |
| 用户手册截图 | 12 节全部至少 1 张；共 15 处图片引用；`doc/assets/user-guide/` 固定 14 张 PNG |
| `doc/DEMO_SCRIPT.md` | 12 个时间片合计 300 秒；每步包含说什么、点什么、看什么；含断网离线备用路径 |
| 文档互链 | README、USER_GUIDE、DEMO_SCRIPT 和项目状态/最终验收入口可互相到达 |
| 链接与图片扫描 | 活动 Markdown 本地链接失效 0；图片路径缺失 0；14 个截图资产 SHA-256 唯一 |

截图只复用以下 A3/A4 正式 `http://127.0.0.1:8000` 证据：

- A4 正式回归任务 `32f92561f4cc4918926e4c2b79b2130b`，目录 `...\01a27351-6c86-7042-ad14-2abaad8945fd\a4-regression\`。
- A4 专项结果任务 `e101af87d25f488bb564e64e5cf41da0`，目录 `...\01a27351-6c86-7042-ad14-2abaad8945fd\a4\`。
- A3 真实部分完成父任务 `e101af87d25f488bb564e64e5cf41da0`，目录 `...\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-live\`。
- A3 真实重试后完成子任务 `7780d6e4db894ad0a50c99e77dc43df1`，目录 `...\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-live-success\`。

A5 改后自动化：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 580 passed，1 个既有 Starlette/httpx 警告 | 27.80 s |
| `npm test` | 90 passed，0 failed | 2.05 s |
| `npm run typecheck` | exit 0 | 0.62 s |
| `npm run build` | exit 0，2925 modules；构建后无额外跟踪文件 | 1.20 s |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `git diff --check` | exit 0，仅文本 LF/CRLF 提示 | 0.12 s |

A5 没有修改 `code/`、`doc/archive/` 或 `thesis/`，没有启动 A6。

## 6A. A6 手机入口与 `/mobile`

A6 新增可信局域网短时访问入口和 React 设备自检页，不扩大为远程部署系统。正式入口仍为单端口 `http://127.0.0.1:8000`，版本保持 `batch-32` / `0.32.0`，活动来源仍为 Crossref、OpenAlex、arXiv。

> A8 状态：以下 A6 手机部署、二维码和 `/mobile` 自检能力已下线，仅作为历史验收记录保留。当前 Web-only 边界见 2A。

### 启动与二维码

| 检查 | 实测结果 |
|---|---|
| 默认 host | `127.0.0.1`；正式 8000 只有 `127.0.0.1` 监听 |
| `-Lan` host | `0.0.0.0`；短时启动后 LAN IP 与回环 health 均成功 |
| 实际内网 IPv4 | `192.168.1.49`，来自带默认网关的 WLAN，不是 VMware Host-Only 或回环地址 |
| 手机 URL | `http://192.168.1.49:8000/`；自检页为 `http://192.168.1.49:8000/mobile` |
| 二维码 | `code/.tmp/wenmai-mobile-qr.png`，773 bytes 有效 PNG；每次 `-Lan` 重新生成，Git 忽略 |
| 缺依赖回退 | 单测返回 `dependency_missing`，提示 `python -m pip install "qrcode[pil]"`，不阻断服务 |
| 现有回环服务 + `-Lan` | 明确拒绝复用，提示先停止该服务再用 `-Lan`，不伪造可访问 URL |
| `-Dev -Lan` | 明确拒绝；既有 `-Dev` 生产单端口行为不变 |
| 健康 / 端口冲突 | 仍要求 `service=wenmai-api`、`runtime=production`、精确版本；非 Wenmai 端口占用仍拒绝 |

`-Lan` 短时实测完成后已停止进程，没有保留 `0.0.0.0` 监听。当前网络配置文件为 `Public`，执行用户不是管理员，且 `cloudflared` 不可用；因此防火墙规则、Private 网络修改和公网隧道只交付命令与边界，未实际执行。

### `/mobile`

| 检查 | `390x844` | `1440x900` |
|---|---|---|
| 页面横向溢出 | `scrollWidth=390`，溢出 0 | `scrollWidth=1440`，溢出 0 |
| 关键触控目标 | 最小 `68×40px` | 最小 `82×40px` |
| `/mobile` 导航入口 | `40×40px` 可见 | 侧栏和顶部入口可见 |
| 服务身份 | `wenmai-api` / `production` / `batch-32` | 同左 |
| 三源布尔 | Crossref、OpenAlex、arXiv 均 true | 同左 |
| 设备信息 | `390×844`、触屏是、DPR 2 | `1440×900`、触屏否、DPR 1 |
| 时间差 | HTTP Date header 秒级结果可见 | 同左 |
| 触控实测 | 通过 | 通过 |

失败注入首次返回 503 时，健康和三源区分别显示“健康接口不可用 / 三源能力暂不可用”，设备环境仍可见；点击“重新检查”后两次请求恢复，三源均为 true。正常、错误和恢复路径均无白屏。浏览器通过 skip link 进入 `#mobile-main`，页面一个 H1，可见按钮/链接都有名称。

浏览器未预期 console error 为 0；两条 `503 Service Unavailable` 资源日志是故意失败注入产生的预期记录。

为回归新增 `/mobile` 导航入口，既有六档视口 × 六视图矩阵使用新 demo 任务 `51770d4c9ebe412bae33dad1b672dfd3` 重跑：59 张截图、console error 0，页面横向溢出、小于 40px 控件、重叠和裁切检查均为 0。

### A6 自动化

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest -q` | 587 passed，1 个既有 Starlette/httpx 警告 | 31.81 s |
| `npm test` | 96 passed，0 failed | 2.05 s |
| `npm run typecheck` | exit 0 | 0.64 s |
| `npm run build` | exit 0，2930 modules；构建后无额外跟踪文件 | 1.28 s |
| `python -m compileall src web app.py scripts\generate_qr.py` | exit 0 | 0.17 s |
| `git diff --check` | exit 0，仅文本 LF/CRLF 提示 | 0.11 s |
| 活动 Markdown 本地链接 | 91 条，失效 0 | — |
| A6 当次 `npm run acceptance:a6` | 4 张截图；正常、failure/recovery 和导航通过；A7 已把当前命令扩展为六档 8 张 | — |

A6 证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27384-e38d-75f0-9354-6a714fcd4100\a6\
```

包含 `a6-mobile-report.json`、`a6-1440-mobile-diagnostics.png`、`a6-390-mobile-diagnostics.png`、`a6-390-health-error.png` 和 `a6-390-recovered.png`。

工作台回归证据位于 `...\a6\workbench-regression\batch32-single-port-report.json` 和对应 59 张截图。

A6 未修改 `doc/archive/`，未恢复 Semantic Scholar，未启动 A7，未创建统一 Reviewer，未 push。临时公网通道不是正式部署方案；真实手机仍需在最终演示网络复核同网段、Private 配置、防火墙和安全软件。

## 7. 六档视口 × 六视图与扩展面板

生产 8000 离线 demo 任务：`32f92561f4cc4918926e4c2b79b2130b`

扩展矩阵共 60 条检查、59 张截图、`consoleErrors=0`：

| 视口 | 六视图 | 高级设置 | 论文详情 | 方向待办 | 页面横向溢出 |
|---|---|---|---|---|---|
| `1440x900` | 6/6 | 通过 | 通过 | 通过 | 0 |
| `1280x800` | 6/6 | 通过 | 通过 | 通过 | 0 |
| `1160x800` | 6/6 | 通过 | 通过 | 通过 | 0 |
| `1024x768` | 6/6 | 通过 | 通过 | 通过 | 0 |
| `768x1024` | 6/6 | 通过 | 通过 | 通过 | 0 |
| `390x844` | 6/6 | 通过 | 通过 | 通过 | 0 |

每个“视口 × 视图”滚动扫描全页可见交互目标，检查：

- `scrollWidth <= clientWidth + 1`；
- 宽或高小于 40px 的可见控件为 0；
- 超出视口且不属于结果 Tab 内部滚动容器的控件为 0；
- 被 `hidden/clip` 裁切的标题、按钮和 summary 为 0；
- 可见交互控件重叠为 0。

扩展面板：

- 高级设置：六档全部展开并可操作；超时、强制刷新、低质量记录均可见。
- 论文详情：六档均从右侧/底部打开，关闭按钮首焦点、Tab 循环、Escape 关闭、焦点返回、背景 `inert` 和滚动锁通过。
- 方向待办：六档均打开，搜索、排序、状态、Markdown 导出和 item 操作可见；`390×844` 面板边界为 `0–390px`，页面 `scrollWidth=390`。
- 六 Tab 保持单行，每项至少 `84×40px`，唯一 Tab 停靠点、方向键和 Home 键通过。

`390×844` 的高级设置、六视图、详情抽屉和待办面板均为 `scrollWidth=documentElement.clientWidth=390`，无页面级横向滚动。

## 8. 异常与边界路径

隔离 8043 假 fetcher 报告：`a3-error-paths-report.json`

| 路径 | 任务号 | 结果 |
|---|---|---|
| 网络策略阻断 | `36bd9fb075f042d4b546fc8f9cea1ccc` | `failed`，任务与三源均为 `network_restricted`；页面标题“网络策略限制了外部学术 API”，不显示通用“检索失败” |
| 单源 429 | 父 `a318ef8e3e2448dfae7dbe23cf7872b7`；重试 `47ab357e7a764623b97032af871a981b` | 父任务 `partial`，OpenAlex `rate_limited` 且 `retryable=true`；页面含“上游限流，稍后可重试”；重试后 `completed`，合并三源 success |
| 全部来源限流 | `e779b263ea084dd69db3e5cd4f901210` | `failed`，三源均 `rate_limited`；页面标题“上游限流”，不显示通用“检索失败” |
| 空结果 | `a32cddacd7844be58872aad7f7fbc5fb` | `completed`，三源均为 `empty`，论文 0；论文视图显示“当前结果没有论文” |
| 任务超时 | `b8d258b4fb9e4010af775934903fe336` | `timed_out`，来源 `timed_out`；页面标题“任务超过时间预算” |
| 用户取消 | `65d2dd4444464152820c397d7cd8d3eb` | `cancelled`；页面标题“任务已取消” |
| 缺失静态资源 | 无任务 | `/assets/*` 为 JSON 404 `asset_not_found`；SPA 深链仍为 200 HTML |

同类既有契约继续通过：

- 部分失败与失败来源重试合并：`07ef38a2bfb64818bc2c78c80340f865` → `9ebac4be2bbf44e3aae63f6a90cae947`。
- 低质量默认过滤、显式开启后保留：任务 `b02cdba336be4b50857216ee6de3e78b`。
- 下载失败重试、轮询失败恢复、分享 URL 恢复、结果恢复失败重试和 409 重试冲突均在 40 张截图矩阵内通过。
- 旧空 `result.sources` 回退任务来源由后端与前端契约覆盖。

## 9. 浏览器与真实数据证据

A3 生产扩展矩阵：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-production-expanded\
```

包含 `batch32-single-port-report.json` 和 59 张 PNG。重点文件：

```text
390x844-advanced-settings.png
390x844-paper-detail.png
390x844-direction-todo.png
390x844-overview.png
390x844-trends.png
390x844-keywords.png
390x844-citations.png
390x844-topics.png
390x844-papers.png
```

A3 异常路径：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-errors\
```

包含 7 张截图和 `a3-error-paths-report.json`。

A3 真实首次检索：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-live\
```

A3 真实重试后完整成功：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-live-success\
```

包含 3 张截图和 `a3-live-success-report.json`。

A3 假 fetcher 回归与 A2 待办：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-fake-existing\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-todos\
```

- 假 fetcher 回归：40 张截图、46 项检查通过。
- A2 待办任务 `45fd731f0a2e42d7aa235e40280415f6`：10 组检查、3 张截图、非预期 console error 0；另有 2 条故意失效 job 的预期 404 资源日志。

## 10. 自动化改后基线

2026-12-14 在 A4 工作树上执行：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 580 passed，1 个既有 Starlette/httpx 警告 | 26.39 s |
| `npm test` | 90 passed，0 failed | 1.58 s |
| `npm run typecheck` | exit 0 | 0.49 s |
| `npm run build` | exit 0，2925 modules；构建后无额外跟踪文件 | 1.03 s |
| `python -m compileall src web app.py scripts\batch23_acceptance_server.py` | exit 0 | 0.11 s |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示 | 0.10 s |

## 11. 验证边界

- 真实检索首次 arXiv 受到 429，限流事实已保留；完整成功依赖一次失败来源重试和父任务快照合并。
- 8043 异常路径由主题触发的假 fetcher 产生，用于验证错误分类和 UI，不代表真实上游当次状态。
- 外部 API 仍受网络、限流、字段漂移和保留策略影响；真实任务号只在本地数据保留期内可读取。
- 任务执行器仍是单进程线程池；多进程部署需要共享队列和跨进程锁。
- 结果公开窗口仍限制论文、关键词、引用、作者、期刊和图规模，完整数据由报告导出承担。
- A2 待办只在当前浏览器保存；故意失效任务会产生预期 404 资源日志，不计为 console error。
- A4 下拉刷新只重新读取当前 job 已保存的公开结果，不重新调用学术 API；需要更新上游数据时应重试失败来源或新建检索。
- GB/T 7714 输出只使用统一 Paper 模型已有字段；缺少卷、期、页码、出版社时不生成占位或推测值。会议类型由 venue 文本识别，属于字段降级规则。
- BibTeX 选择不写入持久化存储，离开论文视图或切换 job 后不保证恢复；导出只在当前结果集内进行。
