# 项目当前状态（A5-A8 归档快照）

> 归档说明：本文件保留 A9 合并前的阶段状态与 A5-A8 详细执行过程，不再承担当前状态。当前阶段、基线、限制和 B01 门禁以 `doc/PROJECT_STATUS.md` 为准。

**更新时间：** 2026-12-14

**当前阶段：** 阶段 A - Web 收尾重开

**当前批次：** A8 Web-only 收敛、截图缺陷修复与来源健康重构（完成）

**基线提交：** `4f32c26 docs: initialize thesis workspace`（保留 B0 论文骨架；B01 暂停）

**当前产品基线：** Batch 32 + A2 方向待办升级 + A3 质量修复 + A4 引用导出与响应式 Web 工作流 + A7 总验收修复 + A8 Web-only 收敛与来源健康重构。API/前端版本仍为 `batch-32` / `0.32.0`，活动来源固定为 Crossref、OpenAlex、arXiv。

## A8. Web-only 收敛与来源健康重构

**状态：** 完成。阶段 A 在 A7 关闭后因 A8 Web 收尾重新开启；B0 论文骨架提交保留，B01 暂停。

**阶段门禁：** A8 完成后仍需执行 A9 文档总合并；A8/A9 均完成并提交后，才等待用户批准进入阶段 B。A8 不启动 A9、不进入 B01、不修改 `thesis/`、不 push。

**输入：**

- A7 产品基线、A6 手机访问实现与两张真实问题截图；
- 当前三源结果、逐源抓取/质量保留/过滤/去重计数和任务状态；
- 1440、1280、1160、1024、935 和 390 宽度浏览器状态。

**输出：**

- 只保留响应式 Web，不再提供 `-Lan`、内网 URL/二维码、`qrcode` 依赖、`/mobile` 页面或入口；
- 首屏标题不再被 sticky 顶栏遮挡，顶部图标可辨认且有 tooltip/可访问名称；
- 来源健康图表与列表共享单一视图模型，四状态颜色、图例、tooltip 和计数文案一致；
- 聚焦测试、完整自动化、六档浏览器矩阵和正式 8000 验收证据。

**验收标准：**

1. 生产源码和依赖不存在 A6 手机部署路径；通用 SPA、health、capabilities、静态资源契约继续通过。
2. 截图中的 sticky 遮挡、空白图标、来源健康挤压/重叠和成败语义冲突均有失败优先回归用例。
3. 来源健康在 1440、1280、1160、1024、935 和 390 宽度可读，页面无横向溢出、裁切或侧栏覆盖。
4. 改后 `pytest >= 590`、`npm test >= 101`，typecheck/build/compileall/diff check 通过，正式 8000 demo 与一次真实/复用结果如实验收。
5. 完成后更新活动文档、清理移动功能死链，并以本地提交收口；工作树干净，不 push。

### A8 改前基线

2026-12-14 在 `4f32c26`、`main...origin/main [ahead 1]` 上冻结；开始前工作树干净，`thesis/` 保持 B0 提交内容。

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 590 passed，1 个既有 Starlette/httpx 警告 | 31.70 s |
| `npm test` | 101 passed，0 failed | 1.89 s |
| `npm run typecheck` | exit 0 | 0.60 s |
| `npm run build` | exit 0，2930 modules；构建后无额外跟踪文件 | 1.05 s |
| `python -m compileall src web app.py scripts\generate_qr.py` | exit 0 | 0.13 s |
| `git diff --check` | exit 0，仅状态文档 LF/CRLF 提示 | 0.09 s |

### 根因与修复

1. sticky 标题遮挡：改前在 1440 宽度将结果标题滚入视口后，标题顶部为 `0`、顶栏底部为 `65`，重叠 `65px`；935 宽度重叠 `121px`。结果标题和运行中任务标题增加 `app-focus-heading`，桌面滚动净空 80px、窄窗口 144px；六档改后 overlap 均为 0。
2. 空白图标：真实 DOM 为 `/mobile` 自检入口中的 `Smartphone` 图标，在 40px 按钮里对比度与尺寸不可辨认。A8 删除该入口后顶部操作剩 3 个，均有可见 SVG、tooltip 和 `aria-label`。
3. 来源健康：状态色、图例、计数和错误文案原先分散在列表与图表，图表把保留/过滤画成两条独立柱，空结果与过滤接近同色。新增 `lib/sourceHealth.ts` 单一视图模型，四状态改为绿/琥珀/珊瑚/蓝，图表改为单行堆叠并统一 tooltip、表格和概览统计。
4. Tooltip 可操作性：来源健康专项首次运行时数值标签拦截鼠标，导致 hover 30 秒超时；为 `recharts-label-list text` 增加 `pointer-events: none` 后通过。
5. Web-only：删除 `-Lan`、内网 URL、二维码、`qrcode` 依赖、`/mobile` React 页面、入口、A6 脚本与专项测试；通用 health、capabilities、SPA 深链和静态路由测试保留。

### A8 结构审计

- `frontend/src` 全部 TSX 均低于既有 380 行上限；最大为 `DirectionTodoPanel.tsx` 363 行，本轮 `SourceHealth.tsx` 168 行、`SourceHealthBarChart.tsx` 162 行。
- 来源健康格式化和状态映射不再在组件中双写；质量原因标签抽到 `lib/qualityLabels.ts`，论文质量徽标与来源过滤共用。
- 前端生产 `src` 共 117 个 TS/TSX 文件，116 个从 `main.tsx` 可达；唯一未纳入导入图的是 `vite-env.d.ts` 环境声明。
- A6 手机诊断目录、hook、lib、脚本、测试和 Python 依赖全部移除；无空模块、无 QR 依赖、无 `/mobile` 生产分支。
- 保留 `useVisibleItems` observer 与 `PullToRefresh` 的窄窗口/触摸 Web 分支；保留 `mobile-nav-item` 作为 935/390 响应式导航，不把它们误删为 A6 遗留。
- 保留 Streamlit `app.py`、`src/visualization/` 和专属依赖作为已知 legacy 入口；保留历史 `semantic_scholar` 只读兼容，不恢复适配器或新检索。

### A8 改后验证

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 592 passed，1 个既有 Starlette/httpx 警告 | 30.40 s |
| `npm test` | 102 passed，0 failed | 1.77 s |
| `npm run typecheck` | exit 0 | 0.57 s |
| `npm run build` | exit 0，2929 modules；构建前后跟踪状态差异 0 | 1.00 s |
| `python -m compileall src web app.py` | exit 0 | 0.12 s |
| `python -m pyflakes src web app.py` | exit 0 | 0.49 s |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出 | 0.31 s |
| `npm run acceptance:a8` | 六档、59 PNG、console error 0 | Browser |
| `npm run acceptance:a8-source-health` | 三状态 × 两档、12 PNG、console error 0 | Browser |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示 | 0.10 s |

正式 8000 浏览器矩阵 demo 任务 `cb22ded5e6664e0e8000ea4c762855ab`：Web-only 表面、来源健康表面、六档 × 六视图、高级设置、详情、待办、Tab 和 sticky 标题全部通过；59 张唯一 PNG，console error 0。来源健康专项使用 demo `08f05d3438f646928684573944dc9a48`、部分失败复用 `8a279d0f212449ffb49791661042c735` 和质量过滤复用 `014d80b4084f4ca5a45481c93adb029d`，1440/935 两档共 12 张截图。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a273ed-359d-7eb1-9379-0e209f9492d9\a8-matrix\
C:\Users\JJ\.codex\visualizations\2026\12\14\01a273ed-359d-7eb1-9379-0e209f9492d9\a8-source-health\
```

### A8 修改文件

- Web-only/A6 下线：`code/start.ps1`、`code/requirements.txt`、`code/frontend/package.json`、`code/frontend/src/App.tsx`、`code/frontend/src/components/layout/AppShell.tsx`、已删除的 `src/features/mobile/`、`useMobileDiagnostics.ts`、`mobileDiagnostics.ts`、A6 脚本/测试、`scripts/mobile-access.ps1`、`scripts/generate_qr.py`。
- 来源健康：`code/frontend/src/lib/sourceHealth.ts`、`qualityLabels.ts`、`features/search/SourceHealth*.tsx`、`charts/SourceHealthBarChart.tsx`、`charts/chartTokens.ts`、`features/overview/ResultsOverview.tsx`。
- 标题与验收：`ResultsHeader.tsx`、`JobProgress.tsx`、`styles/index.css`、`scripts/batch26-single-port-acceptance.mjs`、`scripts/a8-source-health-acceptance.mjs`、`tests/a8-contracts.test.mjs`、`tests/a8_web_only_contracts.py`、`tests/test_web_health_contracts.py`、`tests/test_start_scripts.py`、`tests/test_frontend_build.py`。
- 文档：根 `AGENT.md`、`README.md`、`PRODUCT.md`、`DESIGN.md`、`code/README.md`、`doc/PROJECT_STATUS.md`、`FINAL_ACCEPTANCE.md`、`DOC_INDEX.md`、`CHANGELOG.md`、`DEVELOPMENT_WORKFLOW.md`、`USER_GUIDE.md`、`DEMO_SCRIPT.md`；移动后的 `archive/history/MOBILE_ACCESS_A6.md`。

### A8 交接块

**完成项：** 阶段 A 重开后的 A8 Web-only 收敛、两张截图缺陷修复、来源健康单一视图模型、A6 文档归档、六档浏览器矩阵、三状态来源健康专项、完整回归和本地提交均完成。B01 保持暂停，未修改 `thesis/`，未恢复 Semantic Scholar，未启动 A9 或最终 Reviewer，未 push。

**未完成项：** A9 文档总合并尚未启动；本轮按要求不启动最终 Reviewer。真实外部检索未重新发起，部分失败与质量过滤使用已保存任务并在文档中明确标注。

**风险：** 来源健康增加过滤原因明细后侧栏高度上升，后续若新增多类过滤原因或超长错误文案，仍需在 310px 侧栏和 935px 单列重复本轮重叠/裁切扫描。`/mobile` 作为未知 SPA 深链仍返回完整 Web 工作台，这是通用 fallback 行为，不代表移动自检页存在。A6 历史入口只可从归档读取，后续文档不得重新链接为当前能力。

**下一批前提：** A8 本地提交存在、工作树干净且未 push。A9 只做活动文档总合并、死链和事实去重，不修改产品行为、`thesis/` 或归档历史结论；A9 完成后等待用户批准进入阶段 B。

## A7. 阶段 A 总验收与收尾

A7 只复核 A6 完成后的统一自动化、真实与异常检索、六档浏览器、正式入口、文档、冗余和安全边界。本批没有增加新产品能力，没有修改 `doc/archive/`，没有恢复 Semantic Scholar，没有启动 B0。

### A7 改前基线

2026-12-14 在干净工作树 `62a928e` 上执行，`main...origin/main [ahead 15]`：

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 587 passed，1 个既有 Starlette/httpx 警告 | 32.78 s |
| `npm test` | 96 passed，0 failed | 2.07 s |
| `npm run typecheck` | exit 0 | 0.62 s |
| `npm run build` | exit 0，2930 modules；构建后无额外跟踪文件 | 1.14 s |
| `python -m compileall src web app.py scripts\generate_qr.py` | exit 0 | 0.14 s |
| `python -m pyflakes src web app.py scripts\generate_qr.py` | exit 0 | 0.49 s |
| `python -m vulture src web app.py --min-confidence 80` | exit 0，无输出 | 0.35 s |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示 | 0.12 s |

### A7 实测缺陷与修复

`npm run acceptance:a4` 首次在 `390x844` 复现“打开方向待办”按钮为 `36x40px`，低于 40px 触控门禁。先在 `frontend/tests/ui-contracts.test.mjs` 新增失败优先的触控宽度契约，确认原实现失败；随后只在移动顶部按钮加入 `min-w-10`，重跑聚焦契约、构建和 A4 专项后通过。

统一审查后，加强扫描又发现方向卡片证据摘要被 `line-clamp-3` 纵向隐藏，实际截断 20–40px；移除行数裁切并加入 SSR 契约。Reviewer A 发现的适配器超时、OpenAlex 受限网络标记和混合全源失败分类也均先补失败测试后修复。

修复文件：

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

同时扩展 `code/frontend/scripts/a6-mobile-acceptance.mjs`，把 `/mobile` 从桌面/手机两点扩展到六档，并保留健康/能力 503 后的重试恢复路径。A7 验收器现在使用原始尺寸判断 40px、执行 42 组连续 Tab 序列、扫描普通文本纵向裁切和控件/命中区重叠，并实际下载 Markdown/CSV、恢复分享 URL。

### 真实检索

先在正式 8000 执行普通三源请求，任务 `9568c9d8e18c4f3d8e32650425a36bbe` 为 `completed`，但 `force_refresh=false` 且逐源耗时为毫秒级，因此只作为缓存参考，不作为本批上游真实成功结论。

另建 `force_refresh=true` 的 `software testing`、2021–2026、每源 20 条请求：

| 字段 | 首次父任务 | 一次失败来源重试子任务 | 最终合并结果 |
|---|---|---|---|
| 任务号 | `8a279d0f212449ffb49791661042c735` | `86f4eefe72264b5a9b739e33017782c2` | 同子任务快照 |
| 状态 | `partial` | `partial` | `partial` |
| Crossref | success，20 / 保留 10 / 去重贡献 10 | 父快照保留 | success |
| OpenAlex | failed `rate_limited`，0 | failed `rate_limited`，0 | failed |
| arXiv | success，20 / 保留 20 / 去重贡献 20 | 父快照保留 | success |
| 抓取 / 质量保留 / 去重 | 40 / 30 / 30 | 40 / 30 / 30 | 40 / 30 / 30 |
| 方向 / 相关论文 | 6 / 30 | 6 / 30 | 6 / 30 |

首次 OpenAlex 限流和一次重试后仍限流均如实保留，不把缓存任务或旧 A3 成功任务冒充本批三源完整成功。真实父/重试汇总结论见 `a7-live-summary.json`，真实部分结果的浏览器错误态与重试入口见 `a7-live-browser-report.json`。

### 浏览器矩阵

重启到本批最终源码后的正式 `http://127.0.0.1:8000` 离线 demo 任务 `b732985839b3487d8e30f00271918cff`：

- 六档视口 × 六视图 36 项、六档高级设置 6 项、论文详情 6 项、方向待办 6 项、Tab 焦点 6 项，共 60 项。
- 59 次截图采集对应 59 个唯一 PNG，console error 0；页面横向溢出、越界控件、原始尺寸小于 40px 控件、裁切和文本/命中区重叠均为 0。
- 42 组连续 Tab 序列（36 视图 + 6 高级设置）通过，最小序列 19 个停靠点；隐藏/inert、正 tabindex 和 DOM 顺序检查通过。
- Markdown 6080 字符、CSV 5600 字符实际下载，分享 URL 在新页面恢复通过。
- A2 待办专项 10 组检查、3 张截图、console error 0。
- A4 使用本批真实 `partial` 结果：BibTeX 20 条、20 个唯一 key、5393 bytes；移动端 `20 → 30` 篇，observer 降级和下拉刷新失败保留均通过；4 张截图、console error 0。
- `/mobile` 六档视口及每档连续 Tab 序列通过；连同 390px 故障/恢复共 8 张唯一截图、console error 0。预期日志严格限定为 `/api/health`、`/api/capabilities` 各一条 503。

### 异常路径

隔离 8043 `runtime=acceptance` 服务完成 7 类异常路径、7 张截图、console error 0：

| 路径 | 任务号或结果 |
|---|---|
| `network_restricted` | `c89e2c95d4454f44a5e92caa2ae69617`，failed，三源均为 network_restricted |
| 单源 429 与成功重试 | 父 `64fcd679b43649de873612f2d8aa64a4` partial；子 `547395664488435782de452e76c01dc1` completed，合并三源 success |
| 全源限流 | `1d03c3d8a1224d28bbad9c22dc17c3c2`，failed，三源 rate_limited |
| 空结果 | `4643a72d03464cd889d260b55f71bd58`，completed，三源 empty，0 篇 |
| 超时 | `81855f35a7ff4e279f584a74255a81d8`，timed_out |
| 取消 | `98b4510513fa49aa86941d065aedcb31`，cancelled |
| 静态 404 | 缺失 `/assets/*` 返回 404 `asset_not_found`；SPA 深链仍为 200 |

8043 验收完成后已停止；正式入口仍只监听 `127.0.0.1:8000`，5173 与 8043 均关闭。

### 入口、文档、安全与冗余

- `/api/health` 返回 `service=wenmai-api`、`runtime=production`、`version=batch-32`，与 `web/app.py`、`start.ps1`、`start-backend.ps1` 和前端 `0.32.0` 版本链一致。
- `-Lan` 在现有回环服务上会明确拒绝；短时实测监听 `0.0.0.0:8000`，LAN IP `192.168.1.49`，工作台 `http://192.168.1.49:8000/`、自检页 `http://192.168.1.49:8000/mobile` 和回环/LAN health 均为 200；二维码 773 bytes、PNG 有效，随后恢复默认回环。
- 当前执行用户不是管理员，WLAN 为 `Public`，`cloudflared` 不可用。防火墙、Private 网络修改、公网隧道和真实手机实机访问均未执行，只保留可验证命令和边界。
- 14 份活动 Markdown 文档与白名单精确一致；91 条本地链接、15 处图片引用失效 0；归档链接仅作为历史追溯入口；README 141 行，满足 ≤200；用户手册 12 节、14 张固定 PNG、哈希唯一。
- `git ls-files` 未发现 `.env`、私钥、日志、缓存、二维码、node_modules 或构建资产；仅跟踪 `web/static/dist/.gitkeep`。源码中无真实邮箱或 Key，API capabilities 不含 mailto 值。前端生产源 119 个文件，118 个从 `main.tsx` 可达，唯一未纳入图的是 `vite-env.d.ts` 环境声明；Python pyflakes/vulture 无死模块高置信发现。
- 构建产物不进入跟踪；`git diff --check`、typecheck、build 和完整自动化在统一审查前均通过。

### 统一审查状态

只在实现、文档和审查前自动化稳定后并行启动一次两名独立只读 Reviewer，二者均未修改代码或再派子 Reviewer：

| Reviewer | 结论 | Critical | Important | Minor | 关闭 |
|---|---|---:|---:|---:|---|
| A：代码与数据边界 | With fixes | 0 | 3 | 4 | 全部修复 |
| B：运行与交互 | With fixes | 0 | 3 | 4 | 全部修复 |

Reviewer A 发现：`ApiTimeoutError` 未映射任务超时、OpenAlex transport 丢失网络受限标记、混合全源失败被单一网络错误覆盖。Reviewer B 发现：40px 验收先舍入、焦点顺序覆盖不足、裁切/重叠扫描范围不足。所有 Important 均先补失败优先测试或验收断言后修复；低风险 Minor 一并关闭。

最终全量回归：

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

以上数据为本批最终代码与验收器实际输出；文档更新后仍需再跑链接、安全、端口和 diff 收口检查。

## A6. 当前任务与改前基线

A6 只完成可信局域网手机访问入口、React 移动端自检页、权限与临时隧道说明和对应测试；不扩大为远程部署系统，不启动 A7，不创建统一 Reviewer，不 push。

| 功能 | 输入 | 输出与失败边界 |
|---|---|---|
| `start.ps1 -Lan` | 显式 `-Lan`、当前 Windows 网络接口、Uvicorn 与 Python 环境 | 默认仍监听 `127.0.0.1`；`-Lan` 监听 `0.0.0.0`，选择带默认网关的实际 RFC1918 地址，输出手机工作台 URL，并尝试在 `code/.tmp/wenmai-mobile-qr.png` 重新生成二维码 |
| 二维码 | 手机工作台 URL、可选 `qrcode[pil]` 依赖 | 依赖可用时生成稳定文件名 PNG；依赖缺失或生成失败时只显示安装与手动打开回退，不阻断 Uvicorn |
| `/mobile` | `/api/health`、`/api/capabilities`、浏览器环境 | 展示服务身份、三源布尔能力、viewport、触屏、DPR、HTTP Date 时间差和关键触控目标实测；健康失败仍有设备检查和重试入口 |
| 访问文档 | 本机 IPv4、二维码、防火墙、网络配置文件、代理、端口和 cloudflared | 明确可信局域网边界、管理员防火墙命令、公用网络限制、临时公网隧道关闭要求和敏感环境变量禁带规则 |

验收标准：

1. 默认启动只监听 `127.0.0.1`；只有显式 `-Lan` 才监听 `0.0.0.0`，健康身份、版本、端口冲突和 `-Dev` 现有行为不回退。
2. `-Lan` 不把回环地址当局域网地址；二维码依赖缺失不阻断服务；`.tmp/` 产物保持忽略。
3. `/mobile` 在 `390x844` 无横向溢出，显示真实触控目标测量结果和客户端/服务端时间差，不显示邮箱、API Key、`OPENALEX_MAILTO` 值或完整环境。
4. 健康或能力接口失败时不白屏，提供可重试错误态；键盘、焦点、ARIA 和移动安全区符合现有设计系统。
5. 改后 `pytest >= 580`、`npm test >= 90`，typecheck、build、compileall、diff check 通过，正式 8000 的 `/mobile` 完成 `390x844` 与 `1440x900` 真实浏览器验收。

2026-12-14 在干净工作树 `dfb848e` 上执行，分支为 `main...origin/main [ahead 14]`：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 580 passed，1 个既有 Starlette/httpx 警告 | 28.81 s |
| `npm test` | 90 passed，0 failed | 2.27 s |
| `npm run typecheck` | exit 0 | 0.66 s |
| `npm run build` | exit 0，2925 modules；构建后无额外跟踪改动 | 1.47 s |
| `python -m compileall src web app.py` | exit 0 | 0.12 s |
| `git diff --check` | exit 0 | 0.05 s |

## 0. A5 当前任务与改前基线

A5 只完成对外介绍、用户操作手册、5 分钟答辩演示脚本和相应文档索引/验收记录；不修改产品功能、不新增 UI、不启动 A6、不创建论文。

2026-12-14 在干净工作树 `9576732` 上执行，分支为 `main...origin/main [ahead 13]`：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 580 passed，1 个既有 Starlette/httpx 警告 | 26.82 s |
| `npm test` | 90 passed，0 failed | 1.59 s |
| `npm run typecheck` | exit 0 | 0.52 s |
| `npm run build` | exit 0，2925 modules；构建后无额外跟踪改动 | 1.09 s |
| `python -m compileall src web app.py` | exit 0 | 0.17 s |
| `git diff --check` | exit 0，仅既有 `.gitkeep` LF/CRLF 提示 | 0.13 s |

### A5 改后验证

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 580 passed，1 个既有 Starlette/httpx 警告 | 27.80 s |
| `npm test` | 90 passed，0 failed | 2.05 s |
| `npm run typecheck` | exit 0 | 0.62 s |
| `npm run build` | exit 0，2925 modules；构建后无额外跟踪文件 | 1.20 s |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `git diff --check` | exit 0，仅文本 LF/CRLF 提示 | 0.12 s |
| README 行数 | 97 行，满足 ≤200 | — |
| 活动 Markdown 本地链接 | 81 条，失效 0 | — |
| 用户手册图片 | 15 处引用，缺失 0；14 个固定 PNG 资产哈希唯一 | — |
| 用户手册章节 | 12 个编号章节全部至少 1 张截图 | — |
| 演示脚本 | 12 个时间片合计 300 秒 | — |

本批只修改文档与截图资产，没有修改产品代码、测试契约、archive 或论文目录。

## 1. A4 任务与改前基线

A4 只完成结果页批量导出 BibTeX、论文详情复制 GB/T 7714 引用，以及移动端触底加载与下拉刷新。桌面分页、方向论文范围、相关度排序、活动三源和 A2 待办业务保持不变。

输入与输出：

| 功能 | 输入 | 输出与失败边界 |
|---|---|---|
| 批量 BibTeX | 用户在论文视图中的显式选择 | 下载 `.bib`；空选择禁用；重新检索或切换 job 后选择清空 |
| 复制引用 | 当前论文详情对象 | GB/T 7714-2015 顺序编码制文本写入剪贴板；成功/失败均有中文 live 状态 |
| 移动触底加载 | 当前可见论文、分页状态、移动视口 | 仅移动端自动追加下一页；桌面保留“加载更多”和页大小控制 |
| 下拉刷新 | 页面顶部触摸下拉距离和当前结果 | 成功后刷新当前结果；失败保留旧数据并提示，防止重复请求 |

验收标准：

1. BibTeX citekey 稳定、合法、去重；DOI/arXiv 只写真实值；特殊字符、换行和花括号被转义。
2. GB/T 7714 对期刊、会议/预印本、缺 venue、缺卷期页和特殊字符做字段降级，不编造缺失字段。
3. 移动端使用 `IntersectionObserver` 自动加载；不支持时有可操作降级；下拉刷新有阈值、视觉反馈和 ARIA live。
4. `390x844` 无页面横向溢出，相关触控目标不少于 40px，详情抽屉和待办面板不冲突。
5. 改后 `pytest >= 577`、`npm test >= 80`，typecheck/build/compileall/diff check 通过，正式 8000 浏览器验收 console error 为 0。

2026-12-14 在干净工作树 `7e1ed4c` 上执行，分支为 `main...origin/main [ahead 12]`：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 26.46 s |
| `npm test` | 80 passed，0 failed | 1.55 s |
| `npm run typecheck` | exit 0 | 0.48 s |
| `npm run build` | exit 0，2915 modules；构建后无额外跟踪改动 | 1.01 s |
| `python -m compileall src web app.py` | exit 0 | 0.10 s |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示 | 0.08 s |

### A4 改后验证

| 命令 | 结果 |
|---|---|
| `python -m pytest` | 580 passed，1 个既有 Starlette/httpx 警告，26.39 s |
| `npm test` | 90 passed，0 failed，1.58 s |
| `npm run typecheck` | exit 0，0.49 s |
| `npm run build` | exit 0，2925 modules；构建后无额外跟踪改动，1.03 s |
| `python -m compileall src web app.py scripts\batch23_acceptance_server.py` | exit 0，0.11 s |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示，0.10 s |

A4 正式 `http://127.0.0.1:8000` 专项使用 A3 既有 `partial` 结果 `e101af87d25f488bb564e64e5cf41da0`（29 篇公开论文）：

- 桌面 `1440x900` 首屏选择 20 篇，下载 20 条 BibTeX，citekey 20/20 唯一且全部符合 ASCII/下划线规则；空选择禁用、键盘 Space 选择与清空通过。
- 详情复制得到 `[1]` 开头的 GB/T 7714-2015 期刊引用，剪贴板与成功 live 状态一致；单篇序号说明明确不改变正文编号。
- `390x844` 的 `IntersectionObserver` 由首屏 20 篇自动增至 29 篇；删除 `IntersectionObserver` 后保留“加载更多 20 条”，点击后同样增至 29 篇。
- 下拉刷新使用损坏响应模拟失败，29 篇旧数据保持不变并显示“刷新失败，已保留当前结果”；随后成功刷新显示“结果已刷新”。刷新中重复下拉未产生第二次请求。
- 390px 页面 `scrollWidth=390`，相关触控目标小于 40px 为 0；详情抽屉与方向待办均为 390px，无冲突。
- A4 专项 4 张截图、console error 0；既有 Batch 32 六档视口矩阵重新执行 60 项检查、59 张截图，console error 0。

A4 实测并修复 1 个生产问题：API 在 HTTP 200 但返回损坏 JSON 时会被客户端读成 `null`，刷新路径原先会把旧结果覆盖为 `null`。刷新边界现在校验 job 与 `papers` 结构，非法载荷只触发失败提示，不清空当前列表。

A4 证据：

- `C:\Users\JJ\.codex\visualizations\2026\12\14\01a27351-6c86-7042-ad14-2abaad8945fd\a4\a4-acceptance-report.json`
- `...\a4-regression\batch32-single-port-report.json`

## 2. A3 当前任务与改前基线

A3 只执行最终验收矩阵、真实三源检索、六档视口浏览器审计和异常路径实测；只修复本批实测且可复现的缺陷，不启动 A4，不恢复 Semantic Scholar。

2026-12-14 在干净工作树 `4135936` 上执行，分支为 `main...origin/main [ahead 11]`：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 26.68 s |
| `npm test` | 79 passed，0 failed | 1.73 s |
| `npm run typecheck` | exit 0 | 0.57 s |
| `npm run build` | exit 0，2915 modules；构建后无额外跟踪改动 | 1.17 s |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `git diff --check` | exit 0 | 0.09 s |

### A3 改后验证

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 26.70 s |
| `npm test` | 80 passed，0 failed | 1.73 s |
| `npm run typecheck` | exit 0 | 0.60 s |
| `npm run build` | exit 0，2915 modules；构建后无额外跟踪改动 | 1.15 s |
| `python -m compileall src web app.py scripts\batch23_acceptance_server.py` | exit 0 | 0.12 s |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示 | 0.10 s |

A3 实测并修复 1 个生产缺陷：`390×844` 顶部“文脉”首页链接由 `28×40px` 收缩为不足 40px 触控目标；新增失败优先的前端契约后改为 `40×40px`。

A3 主要证据：

- 真实父任务 `e101af87d25f488bb564e64e5cf41da0` 首次为 `partial`，arXiv 429；失败来源只重试一次得到子任务 `7780d6e4db894ad0a50c99e77dc43df1`，合并后 `completed`，三源各成功 20 条、48 篇去重论文、6 个方向、30 条相关论文。
- 生产扩展矩阵任务 `32f92561f4cc4918926e4c2b79b2130b`：36 项六视图、6 项高级设置、6 项详情抽屉、6 项待办面板、6 项 Tab 焦点检查通过；59 张截图，console error 0。
- 8043 异常专项通过 `network_restricted`、单源 429 与成功重试、全源限流、空结果、超时、取消和静态资源 404，7 张截图，console error 0。
- A2 待办任务 `45fd731f0a2e42d7aa235e40280415f6` 继续通过；仅有故意失效 job 触发的 2 条预期 404 资源日志。

## 3. A2 任务与改前基线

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

## 4. A1 基线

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

## 5. A1 改后验证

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

## 6. 当前交付状态

- React + FastAPI 单端口工作台是正式交付入口：`http://127.0.0.1:8000`。
- 活动检索来源固定为 Crossref、OpenAlex、arXiv；Semantic Scholar 只保留旧结果只读兼容。
- A3 已执行真实三源检索；首次 arXiv 429，按失败来源只重试一次后三源成功，父任务 `partial` 与重试子任务 `completed` 分开记录。
- 正式 8000 已完成六档视口 × 六视图、高级设置、论文详情、方向待办和 Tab 焦点检查；8043 只承担隔离异常路径。
- 当前验收任务号、真实三源结果、六视口矩阵、截图证据和边界只写在 [FINAL_ACCEPTANCE.md](../../FINAL_ACCEPTANCE.md)。
- 正式入口、代码模块、实体/API/数据流契约和测试命令见 [code/README.md](../../../code/README.md)。

## 7. A1 事实迁移映射

| 原文件 | 新位置或处理 | 独有事实的幸存落点 |
|---|---|---|
| `doc/01_开题方案_简版.md` | [archive/thesis-input/01_开题方案_简版.md](../thesis-input/01_开题方案_简版.md) | 题名、研究背景、研究内容、系统功能、技术路线和预期成果原样保留，B0 从归档读取 |
| `doc/02_执行计划与实施流程.md` | [archive/plans/02_执行计划与实施流程.md](../plans/02_执行计划与实施流程.md) | 初始流程、成功标准、风险应对和交付物原样保留；当前流程以 `DEVELOPMENT_WORKFLOW_A8.md` 为准 |
| `doc/03_论文框架与参考文献方向.md` | [archive/thesis-input/03_论文框架与参考文献方向.md](../thesis-input/03_论文框架与参考文献方向.md) | 七章结构、实验设计、评价指标、不足与参考文献方向原样保留，B0 从归档读取 |
| `doc/BATCH_STATUS.md` | [archive/history/BATCH_STATUS.md](BATCH_STATUS.md) | Batch 1-32 标题、提交哈希、测试数字、失败过程、任务号、截图路径和交接原样保留；当前状态改由本文件承担 |
| `doc/CODE_AUDIT.md` | [archive/audit/CODE_AUDIT.md](../audit/CODE_AUDIT.md)；长期有效事实并入 `code/README.md` | 生产、legacy、仅测试/验收分类、长文件保留原因和运行入口边界已写入代码说明；历史审计正文保留 |
| `doc/DATA_MODEL_AND_INTERFACE_SPEC.md` | [archive/design/DATA_MODEL_AND_INTERFACE_SPEC.md](../design/DATA_MODEL_AND_INTERFACE_SPEC.md)；当前契约并入 `code/README.md` | 五类实体、归一化、去重、分析、引用、API、公开窗口和数据流已按源码修订；旧规范正文保留 |
| `doc/DEVELOPMENT_BATCH_PLAN.md` | [archive/plans/DEVELOPMENT_BATCH_PLAN.md](../plans/DEVELOPMENT_BATCH_PLAN.md) | Batch 1-12 目标、执行顺序、Reviewer 和验收规则原样保留，不再承担当前调度 |
| `doc/IMPLEMENTATION_PLAN.md` | [archive/plans/IMPLEMENTATION_PLAN.md](../plans/IMPLEMENTATION_PLAN.md) | 初始任务 1-10、最低可交付版本和旧 Streamlit 路径原样保留，作为历史设计依据 |
| `doc/OPTIMIZATION_BATCH_PLAN_V2.md` | [archive/plans/OPTIMIZATION_BATCH_PLAN_V2.md](../plans/OPTIMIZATION_BATCH_PLAN_V2.md) | Batch 19-29 目标、约束和验收口径原样保留 |
| `doc/PLAN.md` | [archive/plans/PLAN.md](../plans/PLAN.md) | 总体定位、架构、评估方案、计划产出和假设原样保留，由 B0 按需读取 |
| `doc/REVIEW_FINDINGS_2026-12-11.md` | [archive/reviews/REVIEW_FINDINGS_2026-12-11.md](../reviews/REVIEW_FINDINGS_2026-12-11.md) | 复审基线 `45e0cb3`、P0/P1 问题、优点和修复归属原样保留 |
| `doc/WEB_REDESIGN_BATCH_PLAN.md` | [archive/plans/WEB_REDESIGN_BATCH_PLAN.md](../plans/WEB_REDESIGN_BATCH_PLAN.md) | Batch 13-18 Web 重构、视觉方向、技术约束和验收矩阵原样保留 |
| `doc/FINAL_ACCEPTANCE.md` | 活动文件压缩；Batch 18-31 正文移入 [archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md](FINAL_ACCEPTANCE_BATCH_HISTORY.md) | Batch 32 当前事实留在活动文件；早期任务号、失败过程、命令、截图和限制保留在历史文件 |
| `doc/RESUME_CHECKPOINT.md` | 删除，不归档 | 恢复顺序迁入本文件第 7 节；正式入口和验证命令迁入 `code/README.md`；证据入口由本文件和 `DOC_INDEX.md` 承担 |

归档正文保持原内容。除移动产生的路径修正和 `FINAL_ACCEPTANCE` 拆分说明外，不改写历史结论。

## 8. 事实冲突与处理

| 冲突或漂移 | 权威来源 | A1 处理 |
|---|---|---|
| `PROJECT_STATUS.md` 仍写 A00，现场 HEAD 已为 A0 `2e2e475` | Git 提交历史和现场扫描 | 当前批次改为 A1，记录 A0 已完成且未 push |
| `RESUME_CHECKPOINT.md` 仍提示启动 A0 | Git 历史、A0 提交 | 迁移恢复顺序后删除文件 |
| `code/README.md` 写 `pytest 575`、`npm test 64` 和 Batch 31 验收 | A1 现场测试 | 改写为 A1 现场 `577 passed`、`69 passed`，不再复制逐 Batch 能力史 |
| Batch 32 部分正文只列五档视口，但验收脚本和报告为六档 | `batch32-single-port-report.json` 的 36 条矩阵 | 活动验收统一记录六档：1440、1280、1160、1024、768、390 |
| 旧数据规范缺少 `suspected_author_ids`、`source_records`、公开窗口和退役来源约束 | `src/models/`、`web/schemas.py`、`web/serializers.py` | `code/README.md` 按当前源码合并，旧规范归档 |
| `CODE_AUDIT.md` 含多个历史测试数字和旧四源表述 | 当前源码和 A1 测试 | 只迁移长期有效的模块边界；历史数字随归档保留 |
| 2026-12-11 复审写四源和 457 tests | 历史基线 | 明确归档为历史，不作为当前三源运行事实 |

## 9. 文档状态源职责

- 项目规则：根 `AGENT.md`
- 阶段 A 当前状态：本文件
- 当前产品最终验收：`doc/FINAL_ACCEPTANCE.md`
- 代码稳定契约：`code/README.md`
- A8 当时开发流程：`DEVELOPMENT_WORKFLOW_A8.md`（归档快照，非当前流程）
- 文档职责索引：`doc/DOC_INDEX.md`
- 文档结构变更：`doc/CHANGELOG.md`
- 历史批次和早期验收：`doc/archive/history/`
- 阶段 B 论文状态：`thesis/plan/STATE.md`，由 B0 创建

## 10. 恢复顺序

1. 运行 `git status --short --branch` 和 `git log -5 --oneline --decorate`，确认 A4 本地提交存在且工作树干净。
2. 读取根 `AGENT.md`、本文件、`doc/DOC_INDEX.md` 和调度员下发的当前任务卡。
3. A8 时修改代码前读取 `code/README.md` 和 `DEVELOPMENT_WORKFLOW_A8.md`（归档快照）。
4. 每批开始先跑完整基线，并把实测结果写回本文件。
5. 需要历史决策时只从 `doc/archive/` 读取，不恢复为活动状态源。

正式入口、环境变量、代码模块、API、数据契约、测试和验收命令统一见 [code/README.md](../../../code/README.md)。

## 11. A2 执行状态

**状态：** 完成；本批已创建单次本地提交，未 push。

A2 已完成 schema v2 与 v1 自动迁移、损坏/非法结构安全回退提示、`jobId + directionId` 去重、待读/在读/已完成状态、加入时间/状态排序、关键词搜索、Markdown 导出、五秒撤销、清空二次确认、失效任务判定与复制关键词降级、方向键/Enter、空态方向入口、移动安全区、背景滚动锁、焦点循环和焦点恢复。

实现没有引入新状态库，没有修改方向推荐、相关论文排序、检索和报告导出。新增浏览器入口：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS = "true"
npm run acceptance:a2-todos
```

## 12. A1 交接块

**完成项：** 12 份历史文档已归档；`FINAL_ACCEPTANCE.md` 已拆分并收敛；`CODE_AUDIT.md` 与数据规范中的长期有效事实已并入 `code/README.md`；`RESUME_CHECKPOINT.md` 事实已迁移并删除；`DOC_INDEX.md`、`CHANGELOG.md`、根 README、AGENT 和开发工作流的受影响路径与职责已收口；完整测试、构建、编译和链接/路径扫描通过；本批以 `docs: consolidate A1 documentation set` 完成单次本地提交，不 push。

**未完成项：** 本批无。

**风险：** 归档文档的路径引用、未来 `thesis/` 路径和当前活动链接必须在同一个扫描器中区分；不能为了零断链创建 `thesis/` 或恢复已删除的断点文件。

**下一批前提：** A1 本地提交和提交后干净状态确认完成，且未 push；再由调度员启动 A2。

## 13. A2 交接块

**完成项：** 待办持久化升级为带 `version: 2` 的信封结构；v1 数组自动迁移并保留事项；损坏数据回退为空列表且给出中文提示；状态、搜索、两种排序、Markdown 导出、五秒撤销、清空确认、失效卡、离线校验回退、键盘操作、空态入口、移动安全区和焦点/滚动行为均完成并有自动化证据；正式 8000 demo 专项与既有 36 项浏览器矩阵通过；本批以 `feat: upgrade direction todos to schema v2` 完成单次本地提交，不 push。

**未完成项：** 本批无；A2 不承担最终统一 Reviewer，A7 后由调度员安排。

**风险：** 待办仍按设计只存在当前浏览器；失效校验会在面板打开时对每个唯一 job 读取一次结果接口，未来若增加大量跨任务待办应评估更轻量的可用性接口；A2 专项中的失效 404 属于预期浏览器资源日志，其他 console/page error 仍为零。

**下一批前提：** A2 本地提交和提交后干净工作树确认完成，且未 push；调度员再启动 A3。

## 14. A3 执行状态

**状态：** 完成；本批创建单次本地提交，不 push。

A3 已完成：

- 真实三源检索、首次限流记录和一次失败来源重试；
- `FINAL_ACCEPTANCE.md` 矩阵与源码/测试逐项核对；
- 六档视口 × 六视图的整页交互目标、裁切、重叠、页面横向溢出和 Tab 焦点检查；
- 六档高级设置、论文详情抽屉和方向待办面板；
- 移动端待办 v2、分页/加载更多、方向论文范围、分享 URL、报告与各视图 CSV 导出；
- 断网、单源 429、全限流、空结果、超时、取消、质量门、旧空 sources 回退和静态资源 404；
- `390×844` 品牌首页链接触控目标缺陷的前端契约回归与最小修复；
- 生产 8000、隔离 8043、真实数据成功路径和截图证据。

A3 新增或更新的验收入口：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code\frontend"
$env:WENMAI_HEADLESS = "true"
npm run acceptance:a3-final       # 正式 8000

# 另一个终端启动 code/scripts/batch23_acceptance_server.py --port 8043
$env:WENMAI_ACCEPTANCE_URL = "http://127.0.0.1:8043"
npm run acceptance:a3-errors

$env:WENMAI_A3_LIVE_JOB_ID = "<真实 completed 任务号>"
npm run acceptance:a3-live-success
```

A3 没有修改 archive，没有恢复 Semantic Scholar，没有启动 A4，也没有创建独立 Reviewer。

## 15. A3 交接块

**完成项：** 真实 `software testing` 2021–2026 每源 20 条已完成；父任务首次 `partial` 与 arXiv 一次重试后的 `completed` 分开记录，最终三源成功、60 抓取、50 质量保留、48 篇去重、6 个方向、30 条相关论文。六档 × 六视图及三扩展面板、焦点与触控检查通过；断网、单源 429、全限流、空结果、超时、取消和静态 404 均有任务号、截图和报告。`390×844` 顶部品牌链接 `28×40px` 缺陷已按失败测试修复为 `40×40px`。改后 `pytest 577 passed`、`npm test 80 passed`，typecheck/build/compileall/diff check 通过，构建后无额外跟踪文件。文档、证据和本地提交已收口，不 push。

**未完成项：** 本批无。A4 尚未启动；A7 后的统一最终 Reviewer 尚未创建，按调度要求不提前执行。

**风险：** 真实 A3 首次 arXiv 为 429，完整成功依赖一次失败来源重试和父任务快照合并，不能表述为首次三源全成功。8043 的异常状态由可重复假 fetcher 触发，不代表真实上游当次一致。真实任务号受本地保留策略影响。外部 API 字段漂移、限流和网络策略仍需后续回归。待办仍只保存在当前浏览器。

**下一批前提：** 确认 A3 组件提交 `test: complete A3 quality and browser audit` 位于 `4135936` 之后、工作树干净、未 push；调度员再启动 A4。A4 不得恢复 Semantic Scholar，不得改动本批 archive 或把 8043 纳入正式交付链路。

## 16. A4 执行状态

**状态：** 完成；本批创建单次本地提交，不 push。

A4 已完成：

- 论文列表单篇勾选、本页可见全选/取消、清空选择、已选数量和空选择禁用说明；选择状态与 `job_id` 绑定，重新检索或切换任务不会残留。
- BibTeX 批量下载；citekey 使用可读前缀加身份哈希，限制为 ASCII 字母、数字、下划线和连字符；只写入当前论文真实拥有的作者、年份、venue、DOI 和 arXiv 字段。
- BibTeX 对反斜杠、花括号、`% & # _ $ ^ ~` 转义，并把换行和制表符折叠为空格，避免字段或 entry 注入。
- 论文详情新增“复制引用”；GB/T 7714-2015 单篇使用 `[1]` 并明确说明不影响正文编号；期刊、会议、预印本、缺 venue、缺卷期页分别降级，不补造字段。
- 剪贴板优先使用 Clipboard API；权限拒绝或 API 不可用时回退到临时 textarea + `execCommand("copy")`，成功和失败均使用中文 live 状态。
- `useVisibleItems` 扩展移动端 observer 模式：移动端触底自动读取下一页；桌面和 observer 不可用时保留原“加载更多”和页大小控制。
- 触摸设备页面顶部下拉刷新：64px 阈值、阻尼距离、视觉和 ARIA live 反馈、重复请求锁；失败保留旧结果。
- 刷新载荷校验 job 与 papers；损坏的 200 响应不再覆盖旧结果。

A4 验收入口：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code\frontend"
$env:WENMAI_HEADLESS = "true"
$env:WENMAI_A4_JOB_ID = "<至少 21 篇公开论文的既有结果任务号>"
npm run acceptance:a4
```

专项报告和截图位于：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27351-6c86-7042-ad14-2abaad8945fd\a4\
```

既有 60 项响应式矩阵回归位于：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27351-6c86-7042-ad14-2abaad8945fd\a4-regression\
```

A4 没有启动 A5，没有恢复 Semantic Scholar，没有修改 A2 待办业务，没有创建独立 Reviewer。

## 17. A4 交接块

**完成项：** 批量 BibTeX、选择/job 隔离、稳定 citekey、真实 DOI/arXiv 字段、转义、GB/T 7714 单篇复制、Clipboard API 失败回退、移动触控加载、无 observer 手动降级、触摸下拉刷新、失败保留旧数据、防重复请求、ARIA live、390px 触控目标和详情/待办兼容均完成。后端统一 Paper 新增只读 `arxiv_id` 公共字段，归一化、去重合并、重试快照和公开序列化保持一致。改后 `pytest 580 passed`、`npm test 90 passed`，typecheck/build/compileall/diff check 通过；正式 8000 A4 专项与既有 60 项矩阵 console error 0。

**未完成项：** 本批无。A5 尚未启动；A7 后的统一最终 Reviewer 仍未创建，本批按要求不单独开 Reviewer。

**风险：** 下拉刷新只重新读取当前 job 已保存的公开结果，不会重新请求 Crossref、OpenAlex 或 arXiv；如需重新检索应走失败来源重试或新建检索。当前 Paper 公共模型没有卷、期、页码、出版社，GB/T 输出不会补造这些字段；会议/预印本类型基于已有 venue 与 arXiv 标识降级判断。选择状态只在当前论文视图生命周期内保存，不写入浏览器存储。真实验收使用 A3 既有 29 篇 `partial` 结果，因此专项展示的是部分完成结果，不是一次新的三源全成功检索。

**下一批前提：** A4 本地提交 `feat: add A4 citation and mobile workflows` 存在，提交后工作树干净且未 push；调度员再启动 A5。A5 可直接复用 `bibtex.ts`、`gbtCitation.ts`、`clipboard.ts`、`pullToRefresh.ts` 和扩展后的 `useVisibleItems`，但不得把当前刷新解释为上游重新检索。

## 18. A5 执行状态

**状态：** 完成；本批创建单次本地提交，不 push。

A5 已完成：

- 根 `README.md` 重写为对外介绍，共 97 行；包含一句话定位与问题、核心能力、六视图、React/FastAPI/三源/单端口架构、三步启动、离线演示、手机/内网访问摘要、常见问题和文档导航。
- 新增 `doc/USER_GUIDE.md`，按启动与入口、检索配置与三源、概览、趋势、关键词、引用、选题、论文/BibTeX/GB/T、方向待办 v2、导出分享、移动端和常见错误恢复共 12 节组织。
- 用户手册 12 节均至少引用 1 张截图，共 15 处图片引用；固定复制 14 张 A3/A4 正式 8000 截图到 `doc/assets/user-guide/`，未重新造图。
- 新增 `doc/DEMO_SCRIPT.md`，12 个时间片合计 300 秒，逐步列出“说什么 / 点什么 / 看什么”，覆盖部分失败来源、趋势、关键词图、引用、方向与待办、相关论文、BibTeX、GB/T 和移动端，并提供断网离线 demo 备用路径。
- `README.md`、`USER_GUIDE.md`、`DEMO_SCRIPT.md` 已互链，并回链项目和最终验收状态。
- `DOC_INDEX.md`、`CHANGELOG.md`、`FINAL_ACCEPTANCE.md` 和本文件已更新 A5 记录；`doc/archive/` 未修改。

A5 截图来源：

- A4 正式回归任务 `32f92561f4cc4918926e4c2b79b2130b`：`...\2026\12\14\01a27351-6c86-7042-ad14-2abaad8945fd\a4-regression\`
- A4 专项结果任务 `e101af87d25f488bb564e64e5cf41da0`：`...\2026\12\14\01a27351-6c86-7042-ad14-2abaad8945fd\a4\`
- A3 真实部分完成父任务 `e101af87d25f488bb564e64e5cf41da0`：`...\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-live\`
- A3 真实重试后完成子任务 `7780d6e4db894ad0a50c99e77dc43df1`：`...\2026\12\14\01a27333-bfe0-7391-ad14-c8b7d6f09037\a3-live-success\`

A5 没有启动 A6、创建论文、修改产品功能或新增 UI。

## 19. A5 交接块

**完成项：** 根 README 已收敛为 97 行对外介绍；用户手册 12 节和 14 张固定截图资产完成；5 分钟演示脚本合计 300 秒并覆盖全部指定界面与断网备用路径；文档互链、索引、变更日志、最终验收和状态记录已完成。改后 `pytest 580 passed`、`npm test 90 passed`，typecheck/build/compileall/diff check 通过；81 条活动 Markdown 本地链接失效 0，15 处手册图片引用缺失 0，构建后无额外跟踪文件。

**未完成项：** 本批无。A6 尚未启动；A7 后的统一最终 Reviewer 仍未创建，本批不单独开 Reviewer。

**风险：** 用户手册截图对应 2026-12-14 A3/A4 正式 8000 证据，若后续 UI 或操作词汇变化，必须同步截图和来源映射，不能继续沿用旧图冒充新功能。真实任务号受本地保留策略影响，答辩前需准备当前可读取的 completed/partial 任务，并保留离线 demo 兜底。内网访问说明要求人工监听 `0.0.0.0` 且没有账号系统，只能用于可信局域网短时演示。

**下一批前提：** A5 本地提交 `docs: add A5 user guide and demo script` 存在，提交后工作树干净且未 push；调度员再启动 A6。A6 不得把本批截图或文档描述当成新的产品功能，也不得恢复 Semantic Scholar。

## 20. A6 执行状态

**状态：** 完成；本批创建单次本地提交，不 push。

A6 已完成：

- `start.ps1` 新增显式 `-Lan`。默认和实测仅监听 `127.0.0.1:8000`；`-Lan` 才监听 `0.0.0.0:8000`。`-Dev -Lan` 组合被拒绝，健康身份、版本和端口冲突逻辑保持。
- 内网地址优先从带默认网关的物理网卡选择 RFC1918 IPv4。本机实测 `192.168.1.49`，没有选到 VMware/VirtualBox Host-Only 地址或回环地址。
- `-Lan` 输出手机工作台、`/mobile` 自检页、管理员防火墙命令和 Public 网络提醒；短时实测 `0.0.0.0`、LAN IP health 和 `/mobile` 均为 200 后立即停止。
- 二维码固定输出到 `code/.tmp/wenmai-mobile-qr.png`，实测 773 bytes 有效 PNG；项目依赖增加 `qrcode[pil]`，缺失依赖契约验证只显示安装/手动回退，不阻断服务。
- React 新增真实 `/mobile` 路径，显示 `/api/health` 的 `service/runtime/version`、三源布尔、viewport、触屏、DPR、HTTP Date 时钟差和真实触控目标尺寸。健康或能力失败时设备环境保留，两块错误区域均可重试。
- `/api/capabilities` 新增 `source_capabilities: {crossref, openalex, arxiv}` 安全布尔；健康数组保持不变，邮箱、Key、邮箱配置值和完整环境不进入 `/mobile`。
- 工作台桌面侧栏和顶部操作区新增 `/mobile` 入口；自检页支持 skip link、语义标题、`role=alert`、`aria-live`、键盘和底部安全区。
- 新增 `doc/MOBILE_ACCESS.md`，覆盖同网段步骤、二维码、防火墙、Private 网络、系统代理、Uvicorn host、端口占用树、安全边界和 `cloudflared` 临时备用通道。

A6 最终验证：

| 命令或检查 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest -q` | 587 passed，1 个既有 Starlette/httpx 警告 | 31.81 s |
| `npm test` | 96 passed，0 failed | 2.05 s |
| `npm run typecheck` | exit 0 | 0.64 s |
| `npm run build` | exit 0，2930 modules；构建后无额外跟踪文件 | 1.28 s |
| `python -m compileall src web app.py scripts\generate_qr.py` | exit 0 | 0.17 s |
| `git diff --check` | exit 0，仅既有 LF/CRLF 提示 | 0.11 s |
| 活动 Markdown 本地链接 | 91 条，失效 0 | — |

正式 `http://127.0.0.1:8000/mobile` 浏览器验收：

- `1440x900`：`scrollWidth=1440`、viewport=1440，关键目标最小 `82×40px`，时间差可见，触控结果通过。
- `390x844`：`scrollWidth=390`、viewport=390，顶部 `/mobile` 入口 `40×40px`，关键目标最小 `68×40px`，触控结果通过。
- 健康与能力首次 503 时为明确错误态，设备环境仍可见；点击重试后两条请求均恢复，三源布尔全部为 true。
- A6 当次 4 张 PNG；未预期 console error 0。两条 503 资源错误是故意注入失败路径的预期日志。A7 已将当前命令扩展为六档 8 张，见本文件顶部 A7。
- 页面键盘验收通过 skip link 进入 `#mobile-main`；可见按钮/链接均有名称，页面仅一个 H1。
- 为回归新增导航入口，既有六档视口 × 六视图矩阵以新 demo 任务 `51770d4c9ebe412bae33dad1b672dfd3` 重跑：59 张截图、console error 0，所有页面横向溢出、小于 40px 控件、重叠和裁切检查均为 0。

A6 证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\14\01a27384-e38d-75f0-9354-6a714fcd4100\a6\
```

包含 `a6-mobile-report.json`、`a6-1440-mobile-diagnostics.png`、`a6-390-mobile-diagnostics.png`、`a6-390-health-error.png` 和 `a6-390-recovered.png`。

工作台既有矩阵证据位于同一 A6 目录下的 `workbench-regression\batch32-single-port-report.json` 与 59 张截图。

本机当前网络配置文件为 `Public`；执行用户不具备管理员权限，`cloudflared` 命令也不可用，因此防火墙规则和公网临时隧道没有实际执行。可执行命令、前置条件和回退已写入 `doc/archive/history/MOBILE_ACCESS_A6.md`，不能把未执行项表述为已验收。

## 21. A6 交接块

**完成项：** `start.ps1 -Lan`、实际内网 IPv4、手机 URL、稳定二维码与缺依赖回退；默认回环/显式全网卡监听；`0.0.0.0` 短时启动后关闭；React `/mobile`、服务身份、三源布尔、HTTP Date 时间差、真实触控目标、viewport/触屏/DPR、健康失败和重试；桌面/移动入口；局域网与隧道安全文档。改后 `pytest 587 passed`、`npm test 96 passed`，typecheck/build/compileall/diff check 和 91 条本地 Markdown 链接扫描通过；正式 8000 的 `1440x900` 与 `390x844` `/mobile` 验收完成，既有六档视口 × 六视图矩阵以 59 张截图重跑且 console error 为 0。

**未完成项：** 本批无产品代码、测试或文档未完成项。因当前无管理员权限、网络配置文件为 Public 且未安装 `cloudflared`，防火墙规则、网络配置文件修改和公网隧道只提供命令与排错说明，未执行。A7 和统一最终 Reviewer 均未启动。

**风险：** `-Lan` 没有账号、权限或公网加固系统，只能短时用于可信局域网；二维码依赖 `qrcode[pil]`，缺失时只生成文字 URL；`/mobile` 时钟差依赖秒级 HTTP Date header，不是精确授时。二维码位于被忽略的 `code/.tmp/`，不会进入提交。真实手机仍需在最终答辩网络上复核同网段、Private 配置和防火墙，不能仅凭本机 LAN IP health 代替手机实机。

**下一批前提：** A6 本地提交 `feat: add A6 mobile access diagnostics` 存在，提交后工作树干净且未 push；调度员再启动 A7。A7 曾复核 `start.ps1`、`scripts/mobile-access.ps1`、`/mobile`、`tests/test_a6_contracts.py`、`tests/test_start_scripts.py`、`frontend/tests/a6-contracts.test.mjs` 和 `doc/archive/history/MOBILE_ACCESS_A6.md`；这些 A6 手机部署入口已在 A8 下线，仅保留历史记录。

## 22. A7 交接块

**完成项：** 阶段 A 总验收完成；真实 `force_refresh=true` 三源任务、缓存参考任务、父/子一次重试和最终 `partial` 已分开记录；六档 × 六视图、高级设置、详情抽屉、待办 v2、42 组连续 Tab、`/mobile` 六档、A2/A4 专项和 7 类异常路径通过；移动待办 36px 和方向证据行数裁切两个产品缺陷已按失败测试修复；Reviewer A/B 的 6 Important、7 Minor 全部关闭；最终 `pytest 590 passed`、`npm test 101 passed`，typecheck/build/compileall/pyflakes/vulture/diff check 和文档/安全/端口收口通过。A7 代码与文档使用单次本地提交 `chore: complete A7 stage A acceptance`，随后只执行一次 push。

**未完成项：** 当前用户无管理员权限、WLAN 为 Public、`cloudflared` 不可用，因此 A7 时防火墙规则、Private 网络修改、公网隧道和真实手机实机访问未执行；这些历史边界已归档，且 A8 已下线对应手机部署入口。B0 未启动，按要求留给调度员另开对话。

**风险：** 本批真实 OpenAlex 首次与一次重试均为 429，最终不是三源完整 `completed`；`force_refresh=false` 的缓存任务只作参考。方向证据取消行数裁切后卡片正文可能更长，后续若新增极限长文本仍需在六档矩阵观察。验收器对滚动中的 sticky/fixed 跨层遮挡采用受控例外，但仍会在页面顶部检查 header 自身和首屏布局。提交 SHA 与远端 SHA 由 push 后 `git rev-parse HEAD` 和 `git ls-remote origin refs/heads/main` 在最终门禁交接中报告；Git 提交不能自包含最终提交 SHA。

**下一批前提：** A7 本地提交存在，工作树干净；一次 push 成功且本地/远端 SHA 完全一致后，调度员才可创建独立 B0 对话。B0 只建立 `thesis/` 骨架、状态、技能清单和环境冒烟，不在本对话启动。
