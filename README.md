# 文脉 / Research Atlas

基于多源学术 API 的文献趋势分析与选题辅助平台。系统从 Crossref、OpenAlex、Semantic Scholar 和 arXiv 获取论文，统一去重和分析，并用可追溯证据展示来源状态、年度趋势、关键词、引用关系、核心论文与候选选题线索。

## 当前状态

Batch 1-18 的开发和基础验收已完成，最终统一审查由总调度员在本批完成后启动。

- 四源 Adapter、统一论文模型、缓存、去重、作者/期刊对齐和引用诊断；
- 年度趋势、新兴关键词、关键词共现、引用网络和可解释选题线索；
- FastAPI JSON API、后台任务、逐源进度、取消、超时、结果恢复和报告下载；
- React + TypeScript + Vite + Tailwind CSS + Recharts 科研工作台；
- 离线 demo、最近查询、六类分析视图、论文详情抽屉和 Markdown/CSV 导出；
- 受限网络结构化错误 `network_restricted`，前端提供普通 PowerShell 与离线 demo 恢复路径；
- `web.jobs` 公共导入兼容，内部拆分为任务模型、持久化、执行器和生命周期编排；
- 1440×900、768×1024、390×844 的关键页面与状态已做实际浏览器检查，记录见 `doc/FINAL_ACCEPTANCE.md`。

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
npm install
cd ..
```

开发模式同时启动 FastAPI 与 Vite：

```powershell
cd code
.\start.ps1 -SkipInstall
```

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

## 网络受限

当前执行环境中的真实 Crossref 小样本仍出现 `WinError 10013`。后端会把它归一化为：

```text
network_restricted
```

逐源状态返回 `error_code=network_restricted`，前端不再展示底层套接字堆栈，而是提示：

1. 在普通 PowerShell 中从仓库根目录运行 `code\start.ps1`；
2. 若系统仍拦截外部学术 API，使用离线 demo 完成功能验收。

真实联网结果没有被伪报为成功；详细记录见 `doc/FINAL_ACCEPTANCE.md`。

## 验证

```powershell
cd code/frontend
npm run typecheck
npm run build

cd ..
python -m pytest
python -m compileall src web app.py

cd ..
git diff --check
```

当前验证结果：TypeScript 检查通过、生产构建通过、完整 pytest `555 passed`、编译通过。

## 文档

- [Web 重构批次计划](doc/WEB_REDESIGN_BATCH_PLAN.md)
- [Batch 执行状态](doc/BATCH_STATUS.md)
- [最终验收记录](doc/FINAL_ACCEPTANCE.md)
- [产品定义](PRODUCT.md)
- [设计系统](DESIGN.md)
- [代码与 API 说明](code/README.md)

仓库：<https://github.com/jeglag123/graduate>
