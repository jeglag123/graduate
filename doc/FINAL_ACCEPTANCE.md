# 最终验收记录

## Batch 32 最终审查遗留修复与冗余审计

**验收日期：** 2026-12-13

**基线：** `6a0dd8e`

**API / 前端版本：** `batch-32` / `0.32.0`

### 修复结果

| 审查项 | 结果 | 证据 |
|---|---|---|
| 持久化结果重应用全部公开窗口 | 通过 | 501 作者 / 201 期刊 / 201 关键词 / 1001 引用与图边恢复后分别限制为 500 / 200 / 200 / 1000 |
| 重试合并后的头部完成来源数 | 通过 | 父 Crossref 成功、子 OpenAlex 失败时显示 1 个来源已完成 |
| direction 与 job 隔离 | 通过 | 旧 job 的同名 direction 对新 job 返回 null；新检索 URL 清空 job/view/direction |
| 待办打开原分析 | 通过 | 卡片根 ID `direction-emerging-observability-secure`，hash 命中 details 自动打开；抽屉导航先关闭背景 inert |
| 构建后工作树占位干净 | 通过 | `.gitkeep` 从 Git HEAD blob 精确恢复，真实 build 后无该文件 diff |
| 引用候选边提示 | 通过 | 表边 2、结果图边 4 时显示“另有 2 条候选边未进入当前公开图” |
| 旧结果空 sources 回退 | 通过 | `result.sources=[]` 时回退任务来源，并保留历史退役来源只读状态 |

### 正式 8000 与真实三源

- `/api/health`：`ok / wenmai-api / batch-32 / production`；监听仅 8000，5173/8043 均停止。
- demo 任务 `e4e73579821b4d9bbc723fe98ca1446f`：六档视口 × 六视图 36 项通过，7 张截图，控制台错误 0。
- 真实三源任务 `31d22e832be6446b850123879f72b7fe`：`software testing`，2021–2026，每源 20 条，任务 `completed`。

| 来源 | 状态 | 抓取 | 耗时 |
|---|---|---:|---:|
| Crossref | success | 20 | 2.531 ms |
| OpenAlex | success | 20 | 10.291 ms |
| arXiv | success | 20 | 2.577 ms |

- 60 条去重为 48 篇；论文 20/48，页大小 50 可切换；关键词 30/200；核心论文 6/48。
- 方向 6 个，相关论文 30 条；加入待办、论文范围、相关度排序通过。
- `1440×900`、`1160×800`、`1024×768`、`768×1024`、`390×844` 全部通过；390px `scrollWidth=390`。

### 验证

```text
python -m pytest
577 passed, 1 warning

npm test
69 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

pyflakes / vulture / git diff --check
通过
```

### 证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32\
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32-live\
```

**审查边界：** 未执行 `git push`。

## Batch 31 结果分页、方向待办与关键词相关论文

**验收日期：** 2026-12-13

**基线：** `88e2daf`

**API / 前端版本：** `batch-31` / `0.31.0`

### 结果密度

- 论文默认显示 20/48，加载更多 20 后显示 40/48；每页 20/50/100 选择可切换并重新计算当前显示。
- 关键词默认显示 30/200，加载更多 30 后继续展开；核心论文默认 6/48，查看更多 6 后继续展开。
- 引用表默认 12 条并提供“加载更多 12 条”；真实三源图仅 3 条边，加载行为由 18 条边组件夹具和共享分页契约覆盖。
- 所有受控列表均显示“当前显示 X / 共 Y”，没有静默截断。

### 方向待办

- 方向卡片可“加入待办”，同一 `jobId + directionId` 不重复；按钮切换为“已加入”。
- 待办保存方向 ID/标题/类型/关键词、代表论文、论文范围、加入时间和来源查询。
- 正式 demo 中加入待办后刷新页面，待办仍存在；面板提供打开原分析、查看论文范围、移除和清空。
- 待办面板在桌面为右侧抽屉、390px 为底部面板；Escape、焦点循环和背景 `inert` 已实现，390px 面板横向范围 `0–390px`。

### 方向相关度

- 公式：`0.30 × 关键词重叠 + 0.15 × 题名/摘要命中 + 0.15 × 关键词图邻接 + 0.15 × 引用支持 + 0.10 × 年份新近度 + 0.15 × 元数据完整度`。
- 每篇方向范围论文显示 `0.xx` 相对分数、匹配关键词和中文理由，不显示为概率。
- 相关度排序使用规范 DOI/paper_id 去重，并依次按分数、关键词命中、邻接、引用、年份、完整度、题名和 paper_id 稳定排序。
- 无方向范围时“与当前方向相关度”禁用并提示“从方向卡片筛选到论文后可用”；方向 scope 通过 `direction` URL 参数刷新恢复。

### Web 实操

- `/api/health`：`ok / wenmai-api / batch-31 / production`；只监听 8000。
- demo 任务 `7e5bfbd3d349438b81c8862eec300ccd` 完成六视图、深链刷新、CSV、方向展开、待办刷新、论文范围和相关度检查。
- 真实三源任务 `014d80b4084f4ca5a45481c93adb029d`：`software testing`，2021–2026，每源 20 条；Crossref、OpenAlex、arXiv 各成功 20 条，去重 48 篇。
- 真实方向 6 个、相关论文 30 条；1440/390 方向页无横向溢出。
- 1440×900、1160×800、1024×768、768×1024、390×844 五档视口 × 六视图全部通过；390px `scrollWidth=390`。

### TDD 记录

- 首轮 5 项失败：默认数量/计数、分页 helper、待办 helper、相关度 helper、方向卡片待办入口。
- 第二轮 4 项失败：论文默认相关度、待办面板、导航入口、direction URL scope。
- 修复中 `PapersView.tsx` 492 行触发既有 380 行结构约束，拆出论文行、工具条与 scope 提示组件后转绿。

### 证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31-live\
```

### 自动化验证

```text
python -m pytest
575 passed, 1 warning

npm test
64 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**审查边界：** 未创建 Reviewer/子代理，未执行 `git push`。

## Batch 30 最终审查遗留修复（三源版本）

**验收日期：** 2026-12-13

**基线：** `995e729`

**API / 前端版本：** `batch-30` / `0.30.0`

### 修复结果

| 审查项 | 结果 | 证据 |
|---|---|---|
| 生产健康必须严格要求 `runtime=production` | 通过 | 缺 runtime、acceptance、版本不匹配均拒绝；`start-backend.ps1` 真实调用回归通过 |
| 重试后来源健康使用合并结果并标注重试范围 | 通过 | 浏览器显示 Crossref + OpenAlex；“本次仅重试 OpenAlex”；来源 CSV 含两源 |
| 501 篇公开窗口重算 venue 平均被引 | 通过 | 公开 500 篇平均 249.5，不再返回全量 250.0 |
| 方向代表论文全截断时移除空卡片并重建 readiness | 通过 | 新结果和旧结果恢复均有 501/窗口边界测试 |
| 方向引用证据只统计代表论文之间的边 | 通过 | 自环外相邻边回归从错误值 3 修正为 1 |
| 单来源绝对 deadline 不丢弃其他成功结果 | 通过 | Crossref 成功 + OpenAlex deadline 后任务 `partial`，OpenAlex 为 `timed_out/deadline_exceeded` |
| 缺失静态资源返回 404 | 通过 | `/assets/does-not-exist.js` 返回 `asset_not_found` JSON 404 |
| 重试快照移除完整 raw/source_records | 通过 | 快照无 raw/source_records，作者、关键词和代表性分析字段保留 |

Semantic Scholar 的两项请求级 Key/repr 审查项不适用：该来源已从活动检索退役，新请求字段、执行器和凭据均被拒绝；历史来源只读展示。

### TDD 证据

- 首轮聚焦测试共 9 项失败：venue 平均、方向空卡片、引用边、单来源 deadline、静态资源 404、重试快照、缺失 runtime、start-backend 版本、前端 merged source helper。
- 修复后补充 deadline 错误文案与旧结果 normalized boundary，分别观察到 `error=None`、测试夹具命名错误后继续转绿。

### 正式 8000 实操

- `/api/health`：`ok / wenmai-api / batch-30 / production`；
- 仅 8000 监听，Uvicorn PID `32732`；5173、8043 均停止；
- 离线 demo 任务 `36799c27ed704b8b9de08af16190695d` 完成六视图、深链刷新、方向发现、论文范围和趋势 CSV；
- 真实三源任务 `f89cef8ed525487aa792eca678d9353d`：`software testing`，2021–2026，每源 5 条；

| 来源 | 状态 | 抓取 | 耗时 |
|---|---|---:|---:|
| Crossref | success | 5 | 1.746 ms |
| OpenAlex | success | 5 | 3.559 ms |
| arXiv | success | 5 | 1.364 ms |

- 15 条记录去重为 14 篇；方向 6 个，覆盖 `emerging`、`bridging`、`foundational`；
- 1440×900 与 390×844 方向页均检查证据展开、代表/相关论文和论文范围；
- 六档视口 × 六视图共 36 项通过，来源健康固定三行，页面无横向溢出。

### 隔离浏览器矩阵

- 8043 假 fetcher 任务：父任务 Crossref 成功、OpenAlex 限流；重试后两源合并完成；
- 来源健康显示“合并后的结果来源”“本次仅重试 OpenAlex”；
- 来源 CSV 实际下载并验证 `crossref`、`openalex` 两行；
- 40 张截图断言、三视口 DOM 扫描、CSV、重试 409、分享恢复和抽屉可访问性全部通过。

### 证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-live\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-retry\
```

### 自动化验证

```text
python -m pytest
575 passed, 1 warning

npm test
55 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

pyflakes / vulture / git diff --check
通过
```

**审查边界：** 未创建 Reviewer/子代理，未执行 `git push`。

## Batch 29 移除 Semantic Scholar，保留三源运行

**验收日期：** 2026-12-13

**基线：** `a38497c`

**API / 前端版本：** `batch-29` / `0.29.0`

### 三源契约

- 活动来源固定为 Crossref、OpenAlex、arXiv；搜索表单显示“已选 3/3”。
- 删除 `src/apis/semantic_scholar.py`、`tests/test_semantic_scholar.py` 和旧请求密钥配置。
- `/api/capabilities` 只返回 `openalex_mailto_configured` 与三源 `sources`。
- 历史任务中的 `semantic_scholar` 显示为“已停用来源（历史记录）”，并标记 `retired=true`；不进入新检索、状态图表或失败来源重试。
- OpenAlex 稳定 User-Agent、可选 `OPENALEX_MAILTO`、结构化 429 和部分来源失败处理保留。

### 真实小样本

通过正式 `http://127.0.0.1:8000` 检索 `software testing`，2021-2026，每源 5 条，任务 `9b8a7bdbf30e4cc097ac4f38029a93c7`：

| 来源 | 状态 | 抓取 | 耗时 |
|---|---|---:|---:|
| Crossref | success | 5 | 1.721 ms |
| OpenAlex | success | 5 | 3.457 ms |
| arXiv | success | 5 | 1.861 ms |

- 任务 `completed`，15 条记录去重为 14 篇。
- 页面、任务 JSON、能力接口和来源图表均不再出现 Semantic Scholar 行或对应 429。
- 方向 6 个，覆盖 `emerging`、`bridging`、`foundational`，相关论文 25 条。

### Web 验收

- 正式 8000 单端口完成离线 demo 六视图、深链刷新、趋势 CSV 和方向论文范围检查。
- 1440×900、1280×800、1160×800、1024×768、768×1024、390×844 六档视口 × 六视图通过。
- 来源健康在所有视口固定三行，无越界；390px 页面 `scrollWidth == clientWidth == 390`。
- 真实 1440×900 概览截图明确显示 Crossref、OpenAlex、arXiv 三行来源健康。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26ae9-f2f0-72e2-bf51-0a60153b838b\batch29\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26ae9-f2f0-72e2-bf51-0a60153b838b\batch29-live\
```

主要截图：

- `batch29-live/software-testing-overview-1440x900.png`
- `batch29-live/software-testing-directions-1440x900.png`
- `batch29-live/software-testing-directions-390x844.png`
- `batch29/1160x800-overview.png`
- `batch29/1024x768-overview.png`

### 自动化验证

```text
python -m pytest
563 passed, 1 warning

npm test
54 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**审查边界：** 按要求未创建 Reviewer/子代理，未执行 `git push`。

## Batch 28 新兴方向、交叉方向与相关论文推荐

**验收日期：** 2026-12-12

**基线：** `9099b14`

**API / 前端版本：** `batch-28` / `0.28.0`

### 方向推荐

- 新增 `emerging`、`bridging`、`foundational` 三类方向；每项包含标题、关键词、趋势/中心性/引用/共现证据、原因、代表论文、相关论文、线索强度和数据边界。
- 新兴方向由新兴/上升关键词驱动；交叉方向要求共现两端达到当前关键词图中心性门槛；基础方向要求稳定关键词具备覆盖、中心性和引用证据。
- 相关论文按关键词重叠、关键词图邻接、引用支持、年份和元数据完整度稳定排序；排除代表论文、重复 `paper_id` 和重复 DOI，并为每篇输出中文匹配理由与 DOI。
- 空趋势、空图、空引用图和低质量过滤后的空论文集合均能返回解释；同输入重排后方向和相关论文顺序不变。
- 结果 JSON 增加 `direction_recommendations`，诊断增加 `direction_readiness_messages`；后端 Pydantic 与前端 TypeScript 同步。方向内容不包含 `raw` API 数据、邮箱或 Key。

### demo Web 实操

- 正式 8000 单端口离线 demo 完成三类分组、证据展开、代表/相关论文、DOI 和匹配理由检查。
- 点击“筛选到论文”切换到论文视图并显示当前方向范围；清除范围后恢复当前结果全集。
- 1440×900、1280×800、1160×800、1024×768、768×1024、390×844 六档视口 × 六视图布局矩阵通过。
- 390px 方向页 `scrollWidth == clientWidth == 390`；桌面与移动方向截图均非空。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28\
```

主要截图：

- `1440x900-direction-discovery.png`
- `1440x900-direction-paper-scope.png`
- `390x844-direction-discovery.png`

### 真实小样本

通过正式 `http://127.0.0.1:8000` 检索 `software testing`，2021–2026，每源 5 条，关闭引用元数据。任务 `9f62272ba99a408897919f3e0429e014` 为 `partial`：

| 来源 | 状态 | 抓取 | 说明 |
|---|---|---:|---|
| Crossref | success | 5 | 约 1.28 ms |
| OpenAlex | success | 5 | 约 2,748 ms |
| Semantic Scholar | failed | 0 | `rate_limited`，可重试 |
| arXiv | success | 5 | 约 1.04 ms |

- 去重后 14 篇。
- 方向 6 个，覆盖 `emerging`、`bridging`、`foundational`。
- 相关论文 25 条，每篇均有匹配理由；有 DOI 的论文显示外链。
- 真实桌面与 390px 页面均完成方向展开和论文范围跳转；移动端无页面横向溢出。
- 当前环境 OpenAlex mailto 与 S2 Key 均未配置；页面继续显示“部分来源完成”“上游限流”和“重试失败来源”，没有伪报全源成功。

真实证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28-live\
```

### 自动化验证

```text
python -m pytest
640 passed, 1 warning

npm test
51 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**审查边界：** 按要求未创建 Reviewer/子代理，未执行 `git push`。

## Batch 27 上游限流可靠性、来源配置与真实小样本验收

**验收日期：** 2026-12-12

**基线：** `736b541`

**API / 前端版本：** `batch-27` / `0.27.0`

### 配置与可靠性

- OpenAlex 使用稳定 `Wenmai-Research-Atlas/0.27` User-Agent；设置服务端 `OPENALEX_MAILTO` 后请求包含 `mailto`。
- `/api/capabilities` 返回 `openalex_mailto_configured` 与 `semantic_scholar_key_configured`，未泄露邮箱或 Key。
- 任务错误脱敏覆盖 `OPENALEX_MAILTO`、`S2_API_KEY` 和请求密钥。
- 四源默认按 250ms 错峰启动；最终 429 统一为 `rate_limited`、`retryable=true`。
- 部分成功保持 `partial`；全部来源限流时任务级错误为 `rate_limited`，页面标题为“上游限流”。

### 真实网络探测

| 路径 | 来源 | 结果 |
|---|---|---|
| Python 默认系统代理 `127.0.0.1:7890` | OpenAlex | `429 Retry-After=40902` |
| `NO_PROXY` 直连 | OpenAlex | `200` |
| 直连/代理 | Semantic Scholar | `429`，无 `Retry-After` |
| 直连 | Crossref | `200`，`x-api-pool=public-array` |
| 直连 | arXiv | `200` |

### 正式 Web 实操

- 通过 `code\start.ps1 -SkipInstall` 启动正式 8000 单端口，`/api/health = batch-27/production`。
- 入口：`http://127.0.0.1:8000`；查询：`software testing`，2021–2026，每源 5 条，关闭引用元数据。
- 任务 `7afc63d554654dafbaac78bcec4534fa`：

| 来源 | 状态 | 抓取 | 耗时 | 错误码 |
|---|---|---:|---:|---|
| Crossref | success | 5 | 1.177 ms | null |
| OpenAlex | success | 5 | 2,447.376 ms | null |
| Semantic Scholar | failed | 0 | 1,795.505 ms | `rate_limited` |
| arXiv | success | 5 | 0.896 ms | null |

- 任务 `partial`，去重后 14 篇，重复率 6.7%。
- 浏览器自动检查：
  - `partial_completion_visible=true`
  - `rate_limit_copy_visible=true`
  - `retry_failed_visible=true`
  - 页面不出现整页“检索失败”
- 来源健康显示“上游限流”徽标、OpenAlex mailto 已配置、S2 Key 未配置和匿名每源 20 条建议。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26a2e-68cb-7110-8bc3-9d7c02d4c878\batch27-live\
```

包含 `live-search-report.json` 和 `software-testing-2021-2026.png`。截图 206,564 bytes。

### 自动化验证

```text
python -m pytest
634 passed, 1 warning

npm test
49 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**审查边界：** 按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 28 交接

下一阶段聚焦“新兴方向与相关论文推荐”：用趋势增长、关键词图中心性、引用覆盖和代表论文生成可解释方向卡片，区分热度、增长与引用证据不足，并支持从方向筛选相关论文。S2 429 真实证据必须继续保留；若配置 Key，再做匿名/认证模式对照。

## Batch 26 单端口生产运行与分辨率 UI 修复

**验收日期：** 2026-12-12

**基线：** `b97c801`

**API / 前端版本：** `batch-26` / `0.26.0`

### 单端口入口

- 默认 `code\start.ps1 -SkipInstall` 自动检测并重建过期前端，只启动 FastAPI 8000。
- `/`、`/workspace/results/job-26?view=citations`、`/assets/index-*.js` 均返回 200；未知 API 返回 JSON 404。
- `/api/health` 为 `ok / wenmai-api / batch-26 / production`。
- `/api/capabilities.sources` 返回 Crossref、OpenAlex、Semantic Scholar、arXiv。
- 正式监听仅保留 8000；Vite 5173 和假 fetcher 8043 均已停止。

### Web 实操

- 离线 demo 任务 `5ed692daed314d6b88a0ee5dbbcc0c53` 在 `http://127.0.0.1:8000` 完成。
- 概览、趋势、关键词、引用、选题、论文六视图切换通过。
- `?job=<id>&view=citations` 刷新后仍恢复同一任务和引用视图。
- 趋势视图下载 CSV 成功，文件包含 `year,paper_count,status` 且非空。

### 分辨率矩阵

| 视口 | 六视图 | Tab 顶部偏差 | 页面横向溢出 | 头部按钮重叠 | 区块越界 |
|---|---:|---:|---:|---:|---:|
| 1440×900 | 6/6 | 0 | 0 | 0 | 0 |
| 1280×800 | 6/6 | 0 | 0 | 0 | 0 |
| 1160×800 | 6/6 | 0 | 0 | 0 | 0 |
| 1024×768 | 6/6 | 0 | 0 | 0 | 0 |
| 768×1024 | 6/6 | 0 | 0 | 0 | 0 |
| 390×844 | 6/6 | 0 | 0 | 0 | 0 |

- 1024/1160 六 Tab 单行，每项最小 84×40px。
- 390px 下 Tab 容器内部横向滚动，页面 `scrollWidth == clientWidth`。
- 来源健康四行均完整可见，名称、状态、计数和错误说明无裁切。

截图：

- `C:\Users\JJ\.codex\visualizations\2026\12\12\01a269fc-ac4a-7342-9187-dece343dd801\batch26\1160x800-overview.png`，103,036 bytes。
- `C:\Users\JJ\.codex\visualizations\2026\12\12\01a269fc-ac4a-7342-9187-dece343dd801\batch26\1024x768-overview.png`，94,156 bytes。

### 部分失败状态

8043 确定性假 fetcher 任务 `00739cd07a8c42c684f91441efb9f230`：

- Crossref 成功，OpenAlex 返回 `rate_limited`；
- 结果标题显示“部分来源完成”；
- 结果提示与来源健康均显示“上游限流，稍后可重试”；
- “重试失败来源”可见；页面无“检索失败”；
- 重试后任务 `af8ac5e93f27466ea3b4594a8ea9cde6` 完成并保留成功结果。

受控浏览器矩阵共 46 项检查、40 次截图断言，最小 PNG 42,277 bytes。证据目录：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a269fc-ac4a-7342-9187-dece343dd801\batch26\
```

### 自动化验证

```text
python -m pytest
626 passed, 1 warning

npm test
47 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**审查边界：** 按要求未创建 Reviewer/子代理，未执行 `git push`。

## Batch 25 运行入口隔离与正式后端恢复

**验收日期：** 2026-12-12

**基线：** `ec33b50`

**API / 前端版本：** `batch-25` / `0.25.0`

### 根因与修复

- 8000 原监听 PID 45004 为 `python scripts\batch23_acceptance_server.py --port 8000`；假服务只注册 Crossref/OpenAlex，导致页面报“缺少数据源执行器”。
- 假服务当前硬禁用 8000/5173，默认 8043；端口被非验收服务占用时在 Uvicorn 启动前退出。
- 正式 health 为 `ok / wenmai-api / batch-25 / production`；capabilities 返回四源执行器。
- 8000 当前为 Uvicorn PID 32532，命令不含 `acceptance_server`；5173 为 Vite PID 47444。

### 真实浏览器检索

- 通过 `http://127.0.0.1:5173` 发起 `software testing`，2021–2026，每源 5 条，关闭引用元数据。
- 任务 `7b8c01f33d8042cf990489d24213ff29`：`partial`，去重后 10 篇。
- Crossref 成功 5 条；arXiv 成功 5 条；OpenAlex 和 Semantic Scholar 返回 429 `rate_limited`、可重试。
- 页面无“缺少数据源执行器”，部分失败后结果仍可查看。

证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a269df-250b-75f1-8edb-d312e18a26a6\batch25-live\
```

### 自动化验证

```text
python -m pytest
622 passed, 1 warning

npm test
43 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**审查边界：** 按要求未创建 Reviewer/子代理，未执行 `git push`。

## Batch 24 最终审查修复验收

**验收日期：** 2026-12-12

**修复基线：** `d1c2ba2`

**API / 前端版本：** `batch-24` / `0.24.0`

**范围：** 最终审查提出的 11 类 Critical/Important 与低质量 `quality_flags` Minor；包含代码修复、性能回归、FastAPI/Vite 双入口三视口验收和重新提交。

### 修复结果

| 审查项 | 结果 | 主要证据 |
|---|---|---|
| 作者疑似链接性能与取消 | 通过 | 候选桶比较；2,000 作者 0.021894 秒，5,000 作者 0.058513 秒；子进程 5 秒回归 |
| 质量门误删/漏删 | 通过 | Index 真实论文保留；Copyright、Front Cover、Untitled 变体识别；placeholder 独立标记 |
| 三阶段统计口径 | 通过 | `fetched_count`、`quality_retained_count`、`deduplicated_count` 在任务、结果、概览、报告和 CSV 一致 |
| 公开结果边界 | 通过 | 501 篇回归验证 citations/authors/venues/keywords/graphs 不引用截断外论文 |
| 作者排行身份 | 通过 | 疑似作者连接组聚合为“身份待核验”，合并论文范围，不重复虚构排行 |
| 绝对截止时间 | 通过 | 四源在分页、重试、退避和请求前检查同一 deadline/取消信号 |
| 通用错误重试 | 通过 | 轮询、结果加载、分享恢复、下载失败分别重试；URL 与当前 workspace 保留 |
| CSV 公式注入 | 通过 | 前后端对 `= + - @` 起始单元格增加安全前缀；恶意题名、作者、错误文本测试 |
| retry 快照缺失 | 通过 | 不再退化为公开 500 篇结果；返回 409 `retry_snapshot_unavailable` |
| 移动 SVG 命中区 | 通过 | 390px `role="button"` SVG 节点最小 52.62×48.57px |
| 低质量标记展示 | 通过 | 开关开启后显示“低质量记录”“IEEE 前页”等 `quality_flags` |

### 自动化验证

```text
cd code
python -m pytest
609 passed, 1 warning

python -m compileall src web app.py
exit 0

python -m pyflakes src web tests/test_batch24_contracts.py
exit 0

python -m vulture src web app.py --min-confidence 80
no findings

cd frontend
npm test
39 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ../..
git diff --check
exit 0
```

唯一警告为既有 FastAPI/Starlette TestClient 的 `httpx` 迁移提示。

### 浏览器矩阵

同一份 46 项检查、40 次截图断言矩阵分别在两个入口执行：

- FastAPI 最新构建：`http://127.0.0.1:8043`
- Vite 开发入口：`http://127.0.0.1:5173`
- 视口：`1440×900`、`768×1024`、`390×844`

矩阵覆盖：

- 检索、高级设置、离线 demo、六类结果视图和论文详情；
- 部分来源失败、失败来源重试合并、两类 409；
- 分享链接、URL job/view 恢复、恢复失败重试和结果加载失败重试；
- 轮询连续三次失败后的独立重试；
- 报告下载失败后的独立重试；
- 当前数据 CSV 和报告 CSV；
- 低质量记录开关及 `quality_flags`；
- 页面横向溢出、文字裁切、控件重叠和 `role="button"` 触控扫描。

两入口均通过：

- 46 项检查，其中 32 项为三视口页面级 DOM 检查；
- 40 次截图断言落盘 38 个唯一 PNG，全部通过签名与非空检查；
- 最小 PNG 42,277 bytes；
- 390px SVG 节点最小触控框 52.62×48.57px；
- 网络节点透明命中圆不影响可见节点尺寸。

截图与报告：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a2695e-9565-79b3-ad0e-d2bb27458dcc\batch24\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a2695e-9565-79b3-ad0e-d2bb27458dcc\batch24-vite\
```

代表性截图：

- `1440x900-demo-overview.png`
- `1440x900-partial-retry.png`
- `1440x900-poll-retry.png`
- `1440x900-restore-retry.png`
- `1440x900-result-retry.png`
- `1440x900-download-retry.png`
- `1440x900-low-quality-flags.png`
- `390x844-keywords.png`
- `390x844-citations.png`

### 保留边界

- 真实 Crossref、OpenAlex、Semantic Scholar、arXiv 联网仍需在非受限网络复验。
- 取消后不会再发起新页或新请求；已经进入操作系统的单个 HTTP 请求仍可能等到自身 timeout 返回。
- 单进程线程池部署边界不变，多实例部署仍需共享队列和跨进程锁。

## Batch 23 集成验收

**验收日期：** 2026-12-12

**实现提交：** `007c9fa`

**范围：** Batch 19-23 集成、浏览器/API 失败恢复、响应式矩阵、代码审计、全量回归和最终交付文档。

**审查边界：** 本记录是 Batch 23 开发验收。两个最终审查智能体仍由总调度员在本批完成后统一创建；本分支未提前启动 Reviewer。

### 功能与 API 验收

使用 `code/scripts/batch23_acceptance_server.py` 注入确定性假 fetcher，并由 `code/frontend/scripts/batch23-acceptance.mjs` 驱动本机 Edge：

| 场景 | 结果 | 证据 |
|---|---|---|
| Crossref 成功 + OpenAlex 首次失败 | 通过 | 任务 `partial`，结果保留 Crossref 论文 |
| `POST /api/jobs/{id}/retry-failed` | 通过 | 子任务只请求 OpenAlex |
| 成功结果合并 | 通过 | Crossref 原论文与 OpenAlex 恢复论文同时存在 |
| 已完成任务无可重试来源 | 通过 | 409 `retry_unavailable` |
| 父任务仍在运行 | 通过 | 409 `parent_not_terminal` |
| 分享链接恢复 | 通过 | 新页面恢复同一 job 与 `citations` 视图 |
| 当前数据 CSV | 通过 | 引用 CSV 与报告 CSV 下载、非空且表头正确 |
| 低质量记录开关 | 通过 | 默认过滤；显式开启后论文视图出现目标记录 |

真实外部学术 API 本轮仍未用于成功性验收。当前网络限制没有被伪报为联网成功。

### 浏览器矩阵

视口：

- `1440×900`
- `768×1024`
- `390×844`

页面与状态：

- 检索页与展开的高级设置；
- 概览、趋势、关键词、引用、选题、论文；
- 论文详情抽屉；
- 部分来源失败与重试按钮；
- 分享链接、CSV 按钮和低质量记录开关。

每次视口扫描包括：

1. `documentElement.scrollWidth <= clientWidth`，不允许页面级横向滚动；
2. 当前视口交互元素不超出左右边界；
3. 按钮、链接、输入、select、summary 和自定义 checkbox label 至少 40px；
4. 标题、按钮和 summary 不出现无提示的文字裁切；
5. 全页按垂直步长滚动，检查可见交互控件不重叠；
6. Tab 键盘方向键、Home、`aria-selected` 和 panel 关联；
7. 抽屉打开后背景 `inert`、关闭按钮焦点、Escape 关闭和焦点恢复。

自动化结果：

- 42 项检查通过，其中 32 项为三视口页面级 DOM 扫描；
- 35 次截图断言通过，落到 33 个唯一 PNG 文件；
- 最小 PNG 43,961 bytes，全部通过 PNG 签名和大小检查；
- 未发现页面级横向溢出、当前视口触控目标不足、文字裁切或可见交互控件重叠。

报告与截图：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a2691f-4e61-7881-aafc-2484fd0be035\batch23\
```

### 代码与测试

```text
cd code/frontend
npm test
32 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
585 passed, 1 warning

python -m compileall src web app.py
exit 0

python -m pyflakes src web app.py
exit 0

python -m vulture src web app.py --min-confidence 80
no findings

cd ..
git diff --check
exit 0
```

唯一警告为既有 FastAPI/Starlette TestClient 的 `httpx` 迁移弃用提示，不影响本轮行为。

### 交付结论

- 代码结构、冗余删除、假 fetcher API 链路和三视口浏览器验收均已完成；
- `doc/CODE_AUDIT.md` 记录生产、legacy、test-only、删除和后续保留分类；
- 工作树在文档收尾提交后保持干净；
- 未创建 Reviewer，未执行 `git push`。

## Batch 18 历史验收记录

**日期：** 2026-12-12

**基线提交：** `16f536f125e6b4d132ed598bd578fb93e1c5a878`

**范围：** 全链路集成、视觉调试、结构化网络错误、任务模块拆分、启动脚本、完整测试和交付文档。

**审查边界：** 本文档只记录开发与基础验收。最终代码/数据审查和端到端复验由总调度员在本批完成后统一启动。

## 启动

首次安装：

```powershell
cd code
python -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

开发模式：

```powershell
cd code
.\start.ps1 -SkipInstall
```

- React：`http://127.0.0.1:5173`
- FastAPI：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

只启动后端：

```powershell
cd code
.\start-backend.ps1
```

生产构建：

```powershell
cd code
.\start.ps1 -ServeBuilt -Build
```

## 功能验收

| 能力 | 状态 | 证据 |
|---|---|---|
| 在线检索任务创建、轮询和逐源进度 | 通过（离线/测试） | `test_web_jobs.py`、`test_web_api.py` |
| 取消、超时、失败隔离和恢复 | 通过 | 完整 pytest |
| 离线 demo 全链路 | 通过 | API 测试和浏览器结果态 |
| 概览、趋势、关键词、引用、选题、论文 | 通过 | 1440px 与 390px 截图 |
| 论文详情抽屉焦点循环与恢复 | 通过 | DOM 焦点、Escape、背景 `inert` 检查 |
| Markdown/CSV 报告 | 通过 | Web API 报告测试 |
| 最近查询 | 通过 | 检索后浏览器 localStorage 状态 |
| 网络受限恢复路径 | 通过 | `network_restricted` API/UI 验证 |
| 启动脚本与 health | 通过 | `start.ps1`、health smoke |

## 真实 API 小样本

真实 Crossref 请求仍受当前执行环境网络策略限制：

```text
WinError 10013
以一种访问权限不允许的方式做了一个访问套接字的尝试
```

后端没有返回原始底层堆栈，而是输出：

```json
{
  "code": "network_restricted",
  "message": "当前环境限制了外部学术 API 的网络访问。请在普通 PowerShell 中从仓库根目录运行 code\\start.ps1；如果系统仍拦截套接字，请使用离线 demo 完成功能验收。"
}
```

逐源状态同时返回 `error_code=network_restricted`。前端显示：

1. 在普通 PowerShell 中从仓库根目录运行 `code\start.ps1`；
2. 若系统仍拦截学术 API 套接字，使用“打开离线演示”完成功能验收。

本批没有把真实联网失败记录为成功。离线 demo 已完成 7 篇去重论文、4 个来源、3 条引用关系、趋势、关键词、选题和报告验证。

## 视觉与响应式检查

截图目录：

```text
C:\Users\JJ\.codex\visualizations\2026\12\11\01a26397-6d47-7163-a085-5054820c07b1\batch18
```

已落盘且非空的截图：

- 1440×900：`1440-search.jpg`、`1440-overview.jpg`、`1440-trends.jpg`、`1440-keywords.jpg`、`1440-citations.jpg`、`1440-topics.jpg`、`1440-papers.jpg`
- 768×1024：`768-search.jpg`、`768-overview.jpg`
- 390×844：`390-search-final.jpg`、`390-overview.jpg`、`390-trends.jpg`、`390-keywords.jpg`、`390-citations.jpg`、`390-topics.jpg`、`390-papers.jpg`、`390-error-network.jpg`

检查结果：

- 已检查视口的页面 `scrollWidth` 与 `clientWidth` 一致，没有页面级横向滚动；
- 检索页、结果头部、Tab、指标、论文卡片、表格替代和错误面板未发现文字重叠或裁切；
- 390px 关键词/引用表格改为逐条列表；
- 主要按钮和筛选控件达到至少 40px，移动导航达到 44px；
- 网络图移动端提高标签字号、隐藏次要标签并增强边线对比度；
- 论文抽屉打开后焦点进入关闭按钮，背景根节点 `inert`，Escape 关闭并恢复触发论文焦点；
- 停止额外视觉探索后，未补齐 768px 六类分析视图的逐页截图。

## 验证命令

```text
cd code/frontend
npm run typecheck
exit 0

npm run build
exit 0
dist/index.html
dist/assets/index-6IlX1A7M.css
dist/assets/index-0GdsYhz7.js

cd ..
python -m pytest
555 passed, 1 warning in 8.56s

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

离线 smoke：`/api/health` 返回 `ok/wenmai-api`，生产入口 `/` 返回 200，demo 任务 `completed`，7 篇去重论文，canonical graphs 存在且无顶层重复图字段。

唯一警告为 FastAPI/Starlette TestClient 的 `httpx` 迁移弃用提示，不影响本批功能。

## 代码清理

`web/jobs.py` 从 1,071 行降至约 546 行，并拆分为：

- `web/job_models.py`：任务模型、状态、执行上下文、生命周期和错误分类；
- `web/job_store.py`：任务/结果原子持久化和目录访问；
- `web/job_runner.py`：在线/离线执行器和 fetcher 适配；
- `web/jobs.py`：公共兼容层和 JobManager 生命周期编排。

`from web.jobs import JobManager, PipelineRunner` 及主要模型导入保持兼容。

## 产物与安全

- `code/web/static/dist/*` 构建产物保持忽略，仅提交 `.gitkeep`；
- `code/data/jobs/*`、缓存、输出和 `code/.runtime/` 保持忽略；
- 未发现硬编码 API Key；
- 未执行 `git push`。

## 已知限制

1. 当前环境仍禁止真实外部学术 API，需在非受限网络复验。
2. 768px 分析视图截图不完整，最终端到端审查应补齐。
3. Edge 扩展截图未能可靠合成 React portal 抽屉，但 DOM 命中层、边界、焦点、`inert` 和关闭恢复均已验证。
4. 单进程线程池执行器不支持多实例共享队列。
5. 大规模真实语料实验尚未执行。

## 最终统一修复验收

**修复日期：** 2026-12-12

**修复基线：** `31e780861b02f20c36ed52a39bf2118e2e8a818d`

最终代码/数据审查提出的 Critical 和 Important 项已完成，低风险 Minor 项同步修复。未创建 Reviewer 或子代理。

### 已修复

- 引用边语义统一为“引用论文 -> 被引论文”，UI 与序列化契约一致；
- `web.app` 导入无任务恢复副作用，恢复移动到 ASGI lifespan / 显式启动；
- 分析组件错误进入 `partial` 并在结果页显示诊断；
- 启动时发现并清理无终态记录引用的孤儿结果；
- 活跃 jobId 刷新恢复、最近查询恢复、新检索前结束旧任务；
- canonical `graphs` 契约，论文/关键词默认 500/200 条并返回总数；
- 强制刷新、总超时、引用元数据成本开关和 `include_references` 透传；
- health 必须匹配 `service=wenmai-api`，10013 文案区分本地端口/外部网络；
- 开发模式退出默认保留后端，避免中断后台任务；
- `npm ci`、Trends 隐藏表、Tab ARIA、40px 触控目标、趋势文案、自环、统一视图注册表、Vite 文档代理和任务保留上限；
- venue 平均引用改为只按已知引用值计算。

### 验证

```text
cd code/frontend
npm ci
npm test
9 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
567 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

### 未修复/保留限制

- `Author.aliases` 未做跨来源别名归并，避免低风险范围内误合并作者；
- 真实外部学术 API 仍受当前网络策略影响，需要非受限网络复验；
- 任务执行器仍为单进程线程池，多实例部署需要共享队列和跨进程锁；
- 768px 六类分析视图截图未补齐，本轮未新增视觉重构。
