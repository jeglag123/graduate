# 文脉 / Research Atlas

基于多源学术 API 的文献趋势分析与选题辅助平台。系统从 Crossref、OpenAlex 和 arXiv 获取论文，统一去重和分析，并用可追溯证据展示来源状态、年度趋势、关键词、引用关系、核心论文与候选选题线索。

## 当前状态

当前阶段、批次和验证数字以 [项目当前状态](doc/PROJECT_STATUS.md) 为准。React + FastAPI 是主界面，Streamlit `code/app.py` 仅作为 legacy 入口保留。正式运行已收敛为 FastAPI 单端口：8000 同时服务 React 构建产物与 `/api`，Vite 5173 只在显式开发模式使用。

- 三源 Adapter、统一论文模型、缓存、去重、作者/期刊对齐和引用诊断；
- 年度趋势、新兴关键词、关键词共现、引用网络和可解释选题线索；
- 新兴、交叉和基础三类方向推荐，附带趋势/中心性/引用证据、代表论文和相关论文理由；
- 相关论文按方向关键词、图邻接、引用支持、年份和元数据完整度稳定排序，排除代表论文与重复 DOI；
- 方向卡片可展开证据与论文，并可一键收敛到论文视图的当前方向范围；
- 论文默认显示 20 条并支持每页 20/50/100、关键词默认 30 条、引用边默认 12 条、核心论文默认 6 条；所有受控列表显示“当前显示 X / 共 Y”并提供加载更多；
- 方向卡片支持加入浏览器本地待办，保存 `jobId`、方向、类型、关键词、代表论文、加入时间和来源查询；待办面板支持刷新恢复、去重、移除、清空、打开原分析与跳转论文范围；
- 从方向进入论文范围时默认按“与当前方向相关度”稳定排序，展示匹配关键词、匹配理由和 0–1 相对分数；无方向范围时该排序禁用并说明原因；
- FastAPI JSON API、后台任务、逐源进度、取消、超时、结果恢复和报告下载；
- React + TypeScript + Vite + Tailwind CSS + Recharts 科研工作台；
- 离线 demo、最近查询、六类分析视图、论文详情抽屉和 Markdown/CSV 导出；
- 论文支持选择导出 BibTeX、详情复制 GB/T 7714 引用；移动端支持触底自动加载、无 observer 手动降级和触摸下拉刷新；
- 受限网络结构化错误 `network_restricted`，前端提供普通 PowerShell 与离线 demo 恢复路径；
- `web.jobs` 公共导入兼容，内部拆分为任务模型、持久化、执行器和生命周期编排；
- ASGI lifespan 启动恢复、孤儿结果清理、30 天/100 条终态任务保留上限；
- 刷新后恢复活跃任务，新建检索前取消旧任务，最近查询可恢复任务结果；
- 单一 canonical `graphs` 结果字段，论文默认最多 500 条、关键词默认最多 200 条；citations/authors/venues/graphs 只引用已返回论文，并返回独立上限与完整总数；
- `fetched_count`、`quality_retained_count`、`deduplicated_count` 在任务、结果、概览和 CSV 中统一口径；
- 强制刷新、可配置总超时和质量门开关；
- 论文作者为空时省略作者行，详情只提示一次；列表显示紧凑元数据完整度；
- 论文清单支持年份、来源、最低被引、完整度筛选和稳定排序，并提供当前结果内的作者/期刊排行；
- 部分来源失败时可只重试失败来源，并合并父任务已成功结果；完整快照缺失时明确返回 409，不退化为公开 500 篇结果；
- 重试完成后来源健康、来源 CSV 和结果摘要都使用合并后的全部来源，并明确标注“本次仅重试 X”；
- `job/view` 分享链接可恢复任务和当前分析视图，图表与来源支持当前可见数据 CSV；
- 高级设置可显式包含低质量记录，默认仍由质量门过滤；开启后显示后端 `quality_flags`；
- 作者疑似链接使用候选桶与协作式 deadline/cancel，2,000/5,000 作者实测约 0.022/0.059 秒；同名未确定身份聚合为待核验组；
- 三源共享绝对 deadline，分页、重试和退避前统一检查；轮询、结果加载、分享恢复和下载失败分别重试；
- 单个来源触发绝对 deadline 时只把该来源标为 `timed_out`，已成功来源仍生成部分结果并可独立重试；
- 前后端 CSV 对公式起始字符做安全处理，390px SVG 网络节点具有至少 40×40px 透明命中区；
- 六类视图 ID、任务状态判断和工作区错误映射均只有一个前端入口；
- 失败来源在任务进度和结果 JSON 中统一保留 `error_code`；
- 假 fetcher 验收服务硬禁用 8000/5173，默认使用 8043；占用检测、`runtime=acceptance` 身份和浏览器目标守卫共同阻止其冒充正式后端；
- `/api/health` 区分 `production/acceptance`；正式启动只复用 `runtime` 属性存在且严格等于 `production`、版本完全匹配的服务；
- `/api/capabilities` 只返回 Crossref、OpenAlex、arXiv 三个实际注册执行器；
- OpenAlex 支持服务端 `OPENALEX_MAILTO` 礼貌池和稳定 User-Agent；能力接口只返回是否配置，不返回邮箱；
- 三源启动按 250ms 错峰，避免同一时刻争抢限流额度；429 来源统一保留 `rate_limited` 与 `retryable=true`；
- 429 限流统一返回 `error_code=rate_limited` 与可重试状态，前端显示中文恢复提示；
- `start.ps1` 默认生产模式，自动发现缺失或过期的前端构建并健康检查；正式入口只有 `http://127.0.0.1:8000`；
- 六视图 Tab 在所有宽度保持单行，窄屏使用容器内横向滚动；来源健康使用容器查询折叠，不裁切名称与状态；
- 来源健康显式显示三源状态，并紧凑提示 OpenAlex mailto 配置；
- Semantic Scholar 已从活动检索移除；旧任务中的该来源只显示为“已停用来源（历史记录）”，不会重新请求或出现在失败来源重试中；
- 部分来源完成使用独立文案，`rate_limited` 显示“上游限流，稍后可重试”，只有无可用结果的终态失败显示“检索失败”；
- 公开结果前 500 篇窗口会重算 venue `paper_count` 与平均被引；代表论文全部被截断的方向卡片会移除并重建 readiness；
- 方向引用证据只统计代表论文之间的引用边；缺失 `/assets/*` 返回 404，不再回退成 200 HTML；
- 失败来源重试快照不再持久化完整 `raw`/`source_records`，保留分析所需字段并避免磁盘膨胀；
- 1024×768、1160×800、1280×800、1440×900、768×1024、390×844 已完成六视图与布局矩阵，记录见 `doc/FINAL_ACCEPTANCE.md`。

## 技术架构

```text
React 工作台
    │  /api
    ▼
FastAPI + 后台任务
    │
    ▼
三源 Adapter → 归一化 → 去重 → 分析 → JSON / Markdown / CSV
```

- Python 3.11+
- FastAPI + Uvicorn
- React 19 + TypeScript
- Vite 8 + Tailwind CSS 4
- Recharts 3
- lucide-react

## 目录

```text
云端api选题/
├── AGENT.md
├── PRODUCT.md
├── DESIGN.md
├── README.md
├── doc/
│   ├── PROJECT_STATUS.md
│   ├── FINAL_ACCEPTANCE.md
│   ├── DEVELOPMENT_WORKFLOW.md
│   ├── DOC_INDEX.md
│   ├── CHANGELOG.md
│   ├── SKILL_EXECUTION_GUIDE.md
│   └── archive/
└── code/
    ├── start.ps1
    ├── start-backend.ps1
    ├── app.py
    ├── requirements.txt
    ├── frontend/
    ├── web/
    │   ├── job_models.py
    │   ├── job_store.py
    │   ├── job_runner.py
    │   └── jobs.py
    ├── src/
    └── tests/
```

## 快速启动

首次安装：

```powershell
cd code
python -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

正式运行（默认单端口生产模式）：

```powershell
cd code
$env:OPENALEX_MAILTO = "your-contact@example.com"
# 当前 Windows 系统代理路径可能触发 OpenAlex 429；按需绕过学术 API 代理
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

配置值只从服务端环境读取，不写入日志、公开 API 响应或前端。不要把真实邮箱或 Key 提交到仓库。

脚本行为：

- 检查 `frontend/src`、Vite/TypeScript 配置与锁文件是否比 `web/static/dist/index.html` 更新；
- 构建缺失或过期时自动执行 `npm run build`；
- 仅启动或复用正式 FastAPI，等待 `/api/health` 返回 `batch-32/production`；
- 根路径、SPA 深链和 `/assets/*` 都由 FastAPI 返回，未知 `/api/*` 仍返回 JSON 404；
- 最终唯一入口：`http://127.0.0.1:8000`。

开发模式（非最终入口）：

```powershell
cd code
.\start.ps1 -Dev -SkipInstall
```

- Vite：`http://127.0.0.1:5173`，仅供本地热更新；
- 最终入口仍以构建后的 `http://127.0.0.1:8000` 为准；
- `-StopBackendOnExit` 只用于 `-Dev`，控制开发会话退出时是否停止后端。

只启动后端：

```powershell
cd code
.\start-backend.ps1
```

兼容旧命令；默认脚本已等同于生产构建并服务：

```powershell
cd code
.\start.ps1 -ServeBuilt -Build
```

最终只打开 `http://127.0.0.1:8000`。

## 离线演示

工作台中的“打开离线演示”调用 `POST /api/demo`，使用仓库内 fixture 完成去重、趋势、图谱、选题和报告生成，不访问外部学术 API。断网、答辩彩排和接口回归都可用。

## 真实联网状态

2026-12-13 通过正式单端口 `http://127.0.0.1:8000` 实际检索 `software testing`（2021-2026，每源 20 条），任务 `31d22e832be6446b850123879f72b7fe` 为 `completed`：

- Crossref：成功 20 条；
- OpenAlex：成功 20 条；
- arXiv：成功 20 条；
- 60 条记录去重后 48 篇，三源均成功；
- 论文清单首屏显示 20/48，点击“加载更多 20 条”和切换到每页 50 条均通过；
- 关键词共 200 条，默认显示 30，点击“加载更多 30 条”通过；
- 核心论文默认显示 6/48；真实引用图为 5 个节点、3 条边，因此本轮真实样本未触发引用表 12 条以上的加载更多，组件与 18 条边夹具契约已覆盖；
- 真实样本生成 6 个方向，覆盖 `emerging`、`bridging`、`foundational`，相关论文 30 条；
- 方向进入论文后默认选中“与当前方向相关度”，页面显示匹配关键词、匹配理由和 `0.xx` 相对分数；390px 无横向溢出。

验证设置 `NO_PROXY` 绕过系统代理后，Crossref、OpenAlex 和 arXiv 均返回 200。响应、来源健康、图表和页面正文均不再出现 Semantic Scholar 行或对应 429；OpenAlex mailto 仍保留为可选礼貌池配置。

真实浏览器证据：

```text
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32-live\
```

## 验证

```powershell
cd code/frontend
npm ci
npm test
npm run typecheck
npm run build

cd ..
python -m pytest
python -m compileall src web app.py

cd ..
git diff --check
```

当前验证结果：`npm test` 69 passed、TypeScript 检查通过、生产构建通过、完整 pytest `577 passed`、编译通过。

当前验证组合：Python 3.12.1、FastAPI 0.167.0、Uvicorn 0.49.0、Pydantic 2.12.5、pytest 9.1.1、Node.js 22.14.0、npm 10.9.2；前端包版本 `0.32.0`，FastAPI 健康版本 `batch-32`，由 `package-lock.json` 固定为 React 19.3.1、Vite 8.4.2、TypeScript 7.0.2。

单端口生产验收：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
npm run acceptance:batch32
```

证据目录：`C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32\`。

真实浏览器检索可复验：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
npm run acceptance:live-search
```

## 文档

- [项目当前状态](doc/PROJECT_STATUS.md)
- [最终验收记录](doc/FINAL_ACCEPTANCE.md)
- [文档索引](doc/DOC_INDEX.md)
- [开发工作流](doc/DEVELOPMENT_WORKFLOW.md)
- [文档结构变更](doc/CHANGELOG.md)
- [技能执行指南](doc/SKILL_EXECUTION_GUIDE.md)
- [Batch 1-32 执行历史](doc/archive/history/BATCH_STATUS.md)
- [Batch 18-31 最终验收历史](doc/archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md)
- [历史代码审计](doc/archive/audit/CODE_AUDIT.md)
- [产品定义](PRODUCT.md)
- [设计系统](DESIGN.md)
- [代码与 API 说明](code/README.md)

仓库：<https://github.com/jeglag123/graduate>
