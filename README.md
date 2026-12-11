# 文脉 / Research Atlas

基于多源学术 API 的文献趋势分析与选题辅助平台。系统从 Crossref、OpenAlex、Semantic Scholar 和 arXiv 获取论文，统一去重和分析，并用可追溯证据展示来源状态、年度趋势、关键词、引用关系、核心论文与候选选题线索。

## 当前状态

Batch 1-16 已完成：

- 四源 Adapter、统一论文模型、缓存、去重、作者/期刊对齐和引用诊断；
- 年度趋势、新兴关键词、关键词共现、引用网络和可解释选题线索；
- FastAPI JSON API、后台任务、逐源进度、取消、超时、结果恢复和报告下载；
- React + TypeScript + Vite + Tailwind CSS 主工作台；
- 字段级中文校验、任务轮询、离线演示、最近查询和响应式概览；
- Vite 构建产物由 FastAPI SPA fallback 直接服务。

Batch 17 将接入 Recharts 分析视图、论文详情抽屉和完整导出界面。

## 技术架构

```text
React 工作台
    │  /api
    ▼
FastAPI + 后台任务
    │
    ▼
四源 Adapter → 归一化 → 去重 → 分析 → JSON / 报告
```

- Python 3.11+
- FastAPI + Uvicorn
- React 19 + TypeScript
- Vite 8 + Tailwind CSS 4
- lucide-react
- 暂不引入图表库；Batch 17 使用 Recharts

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
│   └── BATCH_STATUS.md
└── code/
    ├── start.ps1
    ├── app.py                 # 旧 Streamlit 入口，迁移期保留
    ├── requirements.txt
    ├── frontend/              # React + TypeScript + Vite + Tailwind
    ├── web/                   # FastAPI、任务、序列化和 SPA 静态目录
    ├── src/                   # Adapter、模型、处理和分析引擎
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
.\start.ps1
```

- 前端：`http://127.0.0.1:5173`
- FastAPI：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

也可以使用两个终端：

```powershell
# 终端 1
cd code
python -m uvicorn web.app:app --host 127.0.0.1 --port 8000

# 终端 2
cd code/frontend
npm run dev
```

生产构建由 FastAPI 直接服务：

```powershell
cd code/frontend
npm run build
cd ..
.\start.ps1 -ServeBuilt
```

打开 `http://127.0.0.1:8000`。

## 离线演示

工作台右侧“打开离线演示”调用 `POST /api/demo`，使用仓库内 fixture 完成完整分析，不访问外部学术 API。适用于断网演示、答辩彩排和接口回归。

## WinError 10013

如果日志出现 `WinError 10013`，说明当前环境限制了套接字访问。请把应用放在允许本地应用访问网络的非受限环境中运行。应用启动后，离线演示始终可用；在线来源仍取决于外部 API 与当前网络策略。

## 验证

```powershell
cd code/frontend
npm run typecheck
npm run build

cd ..
python -m pytest
python -m compileall src web app.py
```

前端构建输出到 `code/web/static/dist`。构建产物默认不提交，部署前执行 `npm run build`。

## 文档

- [Web 重构批次计划](doc/WEB_REDESIGN_BATCH_PLAN.md)
- [Batch 执行状态](doc/BATCH_STATUS.md)
- [产品定义](PRODUCT.md)
- [设计系统](DESIGN.md)
- [代码与 API 说明](code/README.md)

仓库：<https://github.com/jeglag123/graduate>
