# 文脉 / Research Atlas

基于多源学术 API 的文献趋势分析与选题辅助平台。系统从 Crossref、OpenAlex、Semantic Scholar 和 arXiv 获取论文，统一去重和分析，并用可追溯证据展示来源状态、年度趋势、关键词、引用关系、核心论文与候选选题线索。

## 当前状态

Batch 1-25 已开发完成。React + FastAPI 是主界面，Streamlit `code/app.py` 仅作为 legacy 入口保留。Batch 25 修复了浏览器验收假 fetcher 服务曾占用 8000、导致 5173 代理到缺执行器后端的问题。

- 四源 Adapter、统一论文模型、缓存、去重、作者/期刊对齐和引用诊断；
- 年度趋势、新兴关键词、关键词共现、引用网络和可解释选题线索；
- FastAPI JSON API、后台任务、逐源进度、取消、超时、结果恢复和报告下载；
- React + TypeScript + Vite + Tailwind CSS + Recharts 科研工作台；
- 离线 demo、最近查询、六类分析视图、论文详情抽屉和 Markdown/CSV 导出；
- 受限网络结构化错误 `network_restricted`，前端提供普通 PowerShell 与离线 demo 恢复路径；
- `web.jobs` 公共导入兼容，内部拆分为任务模型、持久化、执行器和生命周期编排；
- ASGI lifespan 启动恢复、孤儿结果清理、30 天/100 条终态任务保留上限；
- 刷新后恢复活跃任务，新建检索前取消旧任务，最近查询可恢复任务结果；
- 单一 canonical `graphs` 结果字段，论文默认最多 500 条、关键词默认最多 200 条；citations/authors/venues/graphs 只引用已返回论文，并返回独立上限与完整总数；
- `fetched_count`、`quality_retained_count`、`deduplicated_count` 在任务、结果、概览和 CSV 中统一口径；
- 强制刷新、可配置总超时和 Semantic Scholar 引用元数据成本开关；
- 论文作者为空时省略作者行，详情只提示一次；列表显示紧凑元数据完整度；
- 论文清单支持年份、来源、最低被引、完整度筛选和稳定排序，并提供当前结果内的作者/期刊排行；
- 部分来源失败时可只重试失败来源，并合并父任务已成功结果；完整快照缺失时明确返回 409，不退化为公开 500 篇结果；
- `job/view` 分享链接可恢复任务和当前分析视图，图表与来源支持当前可见数据 CSV；
- 高级设置可显式包含低质量记录，默认仍由质量门过滤；开启后显示后端 `quality_flags`；
- 作者疑似链接使用候选桶与协作式 deadline/cancel，2,000/5,000 作者实测约 0.022/0.059 秒；同名未确定身份聚合为待核验组；
- 四源共享绝对 deadline，分页、重试和退避前统一检查；轮询、结果加载、分享恢复和下载失败分别重试；
- 前后端 CSV 对公式起始字符做安全处理，390px SVG 网络节点具有至少 40×40px 透明命中区；
- 六类视图 ID、任务状态判断和工作区错误映射均只有一个前端入口；
- 失败来源在任务进度和结果 JSON 中统一保留 `error_code`；
- 假 fetcher 验收服务硬禁用 8000/5173，默认使用 8043；占用检测、`runtime=acceptance` 身份和浏览器目标守卫共同阻止其冒充正式后端；
- `/api/health` 区分 `production/acceptance`，`/api/capabilities` 返回实际注册的四源执行器且不泄露 Key；
- 429 限流统一返回 `error_code=rate_limited` 与可重试状态，前端显示中文恢复提示；
- 1440×900、768×1024、390×844 已完成检索、六类视图、详情抽屉、部分失败和低质量开关的浏览器矩阵，记录见 `doc/FINAL_ACCEPTANCE.md`。

## 技术架构

```text
React 工作台
    │  /api
    ▼
FastAPI + 后台任务
    │
    ▼
四源 Adapter → 归一化 → 去重 → 分析 → JSON / Markdown / CSV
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
│   ├── WEB_REDESIGN_BATCH_PLAN.md
│   ├── REVIEW_FINDINGS_2026-12-11.md
│   ├── BATCH_STATUS.md
│   ├── PROJECT_STATUS.md
│   └── FINAL_ACCEPTANCE.md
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

开发模式同时启动 FastAPI 与 Vite：

```powershell
cd code
.\start.ps1 -SkipInstall
```

`start.ps1` 会同时校验 `service=wenmai-api`、`runtime=production` 和精确版本 `batch-25`。端口被旧版本、验收服务或其他进程占用时脚本会给出 PID/命令并拒绝覆盖。开发服务器退出时默认保留由脚本启动的后端进程，以免强杀仍在运行的后台任务；如需退出即停止后端，使用 `.\start.ps1 -StopBackendOnExit`。

- 前端：`http://127.0.0.1:5173`
- FastAPI：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

只启动后端：

```powershell
cd code
.\start-backend.ps1
```

生产构建并由 FastAPI 直接服务：

```powershell
cd code
.\start.ps1 -ServeBuilt -Build
```

打开 `http://127.0.0.1:8000`。

## 离线演示

工作台中的“打开离线演示”调用 `POST /api/demo`，使用仓库内 fixture 完成去重、趋势、图谱、选题和报告生成，不访问外部学术 API。断网、答辩彩排和接口回归都可用。

## 真实联网状态

2026-12-12 通过 5173 浏览器入口实际检索 `software testing`（2021-2026，每源 5 条），任务为 `partial`：

- Crossref：成功 5 条；
- arXiv：成功 5 条；
- OpenAlex：429，`error_code=rate_limited`；
- Semantic Scholar：429，`error_code=rate_limited`；
- 去重后 10 篇，页面保持可用，没有出现“缺少数据源执行器”。

限流仍显示结构化、可重试错误；若遇到系统级网络限制，后端继续归一化为 `network_restricted`，不会展示底层套接字堆栈。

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

当前验证结果：`npm test` 43 passed、TypeScript 检查通过、生产构建通过、完整 pytest `622 passed`、编译通过。

当前验证组合：Python 3.12.1、FastAPI 0.167.0、Uvicorn 0.49.0、Pydantic 2.12.5、pytest 9.1.1、Node.js 22.14.0、npm 10.9.2；前端包版本 `0.25.0`，FastAPI 健康版本 `batch-25`，由 `package-lock.json` 固定为 React 19.3.1、Vite 8.4.2、TypeScript 7.0.2。

真实浏览器检索可复验：

```powershell
cd code/frontend
$env:WENMAI_HEADLESS='true'
npm run acceptance:live-search
```

## 文档

- [Web 重构批次计划](doc/WEB_REDESIGN_BATCH_PLAN.md)
- [Batch 执行状态](doc/BATCH_STATUS.md)
- [最终验收记录](doc/FINAL_ACCEPTANCE.md)
- [代码结构与冗余审计](doc/CODE_AUDIT.md)
- [产品定义](PRODUCT.md)
- [设计系统](DESIGN.md)
- [代码与 API 说明](code/README.md)

仓库：<https://github.com/jeglag123/graduate>
