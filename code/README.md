# 文脉 Research Atlas：代码与运行说明

## 当前状态

Batch 1-17 已完成。FastAPI 是主后端，`frontend/` 是 React 主工作台；旧 `app.py` 仅作为 Streamlit 迁移期入口保留。

当前前端支持：

- 研究主题、起止年份、四源选择和每源上限；
- 字段级中文校验与后端 422 字段错误回填；
- 创建任务、轮询整体/逐源进度、耗时和当前阶段；
- 取消、失败、超时、部分失败和结果恢复；
- 本地 fixture 离线演示；
- localStorage 最近查询；
- 概览、趋势、关键词、引用、选题和论文六个结果视图；
- Recharts 趋势/关键词/来源健康图与轻量 SVG 关键词/引用网络；
- 论文详情抽屉、DOI 外链和移动端论文卡片；
- Markdown/CSV 报告下载、409 错误反馈和部分报告说明；
- 1440 / 768 / 390 响应式布局与键盘焦点；
- Vite `/api` 代理和 FastAPI 生产 SPA fallback。

Batch 17 直接消费现有结果 JSON；后端报告补充生成时间、缓存口径、分析完整性和论文附录。

## 目录

```text
code/
├── start.ps1
├── app.py
├── requirements.txt
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── api/client.ts
│       ├── components/
│       ├── charts/
│       ├── features/
│       ├── hooks/
│       ├── lib/
│       ├── styles/
│       └── types/
├── web/
│   ├── app.py
│   ├── jobs.py
│   ├── schemas.py
│   ├── serializers.py
│   └── static/dist/
├── src/
│   ├── apis/
│   ├── models/
│   ├── processing/
│   ├── analysis/
│   └── utils/
└── tests/
```

## 安装

要求 Python 3.11+、Node.js 22+ 和 npm。

```powershell
cd code
python -m pip install -r requirements.txt

cd frontend
npm install
```

依赖由 `package-lock.json` 固定。Batch 17 验证组合为 React 19.3、Vite 8.4、Tailwind CSS 4.3、TypeScript 7、lucide-react 1.90 和 Recharts 3.11。

## 开发运行

推荐使用启动脚本：

```powershell
cd code
.\start.ps1
```

脚本行为：

- 若 8000 端口已有健康 FastAPI，则直接复用；
- 否则在隐藏进程中启动 Uvicorn，并把日志写入 `code/.runtime/`；
- 前台启动 Vite，开发地址为 `http://127.0.0.1:5173`；
- 退出 Vite 后停止由脚本启动的后端。

两个终端方式：

```powershell
# 终端 1
cd code
python -m uvicorn web.app:app --host 127.0.0.1 --port 8000

# 终端 2
cd code/frontend
npm run dev
```

Vite 把 `/api` 代理到 `http://127.0.0.1:8000`。

## 生产构建

```powershell
cd code/frontend
npm run typecheck
npm run build
cd ..
.\start.ps1 -ServeBuilt
```

构建输出固定为 `web/static/dist/`。存在 `index.html` 时，FastAPI 对非 `/api` 路径执行 SPA fallback；未知 API 仍返回 JSON 404。

构建产物被 `.gitignore` 排除，只提交 `.gitkeep` 和前端源码。部署或联调前必须执行一次 `npm run build`。

## Web API

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/health` | 服务健康状态，Batch 17 版本为 `batch-17` |
| `POST` | `/api/search` | 创建后台检索任务，返回 `202` 和 `job_id` |
| `GET` | `/api/jobs/{job_id}` | 轮询任务、逐源进度、耗时、状态和错误 |
| `POST` | `/api/jobs/{job_id}/cancel` | 取消等待中的任务 |
| `GET` | `/api/jobs/{job_id}/result` | 获取完成或部分失败任务的结构化结果 |
| `POST` | `/api/demo` | 创建本地 fixture 离线演示任务 |
| `GET` | `/api/jobs/{job_id}/report?format=md\|csv` | 下载报告 |

检索请求：

```json
{
  "topic": "microservice reliability",
  "start_year": 2020,
  "end_year": 2026,
  "sources": ["crossref", "openalex", "semantic_scholar", "arxiv"],
  "limit_per_source": 20,
  "timeout_seconds": 30,
  "force_refresh": false
}
```

任务状态：

```text
queued / running / completed / partial / failed / cancelled / timed_out
```

来源状态：

```text
queued / running / success / empty / failed / cancelled / timed_out
```

`partial` 表示至少一个来源失败，但其他来源仍生成了结果。结果/报告接口在任务未完成或没有可用结果时返回 `409`。

输入校验失败返回 `422`，字段错误位于 `detail.errors`：

```json
{
  "detail": {
    "code": "validation_error",
    "message": "请求参数校验失败，请检查以下字段",
    "errors": [
      { "field": "topic", "message": "研究主题不能为空" }
    ]
  }
}
```

## 前端接口契约

- `src/types/api.ts`：与 FastAPI 响应一致的 TypeScript 类型。
- `src/api/client.ts`：JSON 请求、中文错误和字段错误解析。
- `src/hooks/useWorkspace.ts`：创建任务、轮询、取消和结果加载状态机。
- `src/features/search/`：检索表单、来源健康、最近查询。
- `src/features/jobs/`：整体/逐源进度、耗时、骨架和取消。
- `src/features/results/`：结果头部、视图切换、导出和视图装配。
- `src/features/overview/`：摘要指标、核心论文和分析入口。
- `src/features/trends/`：缺失年份断线的趋势图和证据分类。
- `src/features/keywords/`：关键词散点、共现网络、节点详情和表格替代。
- `src/features/citations/`：引用统计、核心关系网络和未匹配诊断。
- `src/features/topics/`：线索强度组成、代表论文和趋势依据。
- `src/features/papers/`：响应式论文列表与详情抽屉。
- `src/charts/`：共享图表 token、Recharts 组件和网络 SVG。
- `src/lib/analysis.ts`、`src/lib/paper.ts`：共享派生、排序和格式化逻辑。

Batch 17 不改变后端路由，直接从 `SearchResult` 消费：

```text
summary / sources / papers / keywords / trend / graphs /
keyword_graph / citation_graph / suggestions / diagnostics
```

`AnalysisViewId` 现覆盖 `overview/trends/keywords/citations/topics/papers`。Recharts 视图动态加载，主包不直接包含全部图表运行时。

## 离线演示与网络限制

离线演示使用 `tests/fixtures/sample_papers.json` 和 `sample_citations.json`，经过与在线检索相同的去重、作者/期刊对齐、关键词、趋势、图和选题分析，不访问外部学术 API。

若外部请求出现 `WinError 10013`，说明当前环境拒绝套接字访问。需要把应用放在允许本地应用访问网络的非受限环境；这不影响已启动应用中的离线演示。

`start.ps1` 在检测到启动日志包含 `10013` 时会输出中文提示。

## 测试

```powershell
cd code/frontend
npm run typecheck
npm run build

cd ..
python -m pytest
python -m compileall src web app.py
```

`tests/test_frontend_build.py` 验证：

- 必需前端文件与锁文件存在；
- React、Tailwind、Vite、lucide-react 和 Recharts 依赖存在；
- 图表、结果视图、导出和共享派生模块存在；
- 单个 TSX 文件不超过 380 行，避免继续堆成超长组件；
- Vite 输出到 FastAPI 静态目录；
- dev proxy 指向 `127.0.0.1:8000`；
- 构建完成后 SPA 入口包含 `#root` 和产品名。

现有 `tests/test_web_api.py` 和 `tests/test_web_jobs.py` 覆盖成功、部分失败、全失败、取消、超时、恢复、demo、报告和 SPA fallback。

## 旧 Streamlit 入口

迁移期仍可运行：

```powershell
streamlit run app.py
```

它不再是主交付界面。新功能和验收以 React 工作台为准。

## 已知限制

- 外部学术 API 受网络策略、限流和字段漂移影响；当前环境出现 WinError 10013，真实在线检索未能成功完成。
- 任务执行器是单进程线程池，多进程部署需要共享队列与跨进程存储锁。
- 桌面结果态已实际检查；390px 移动复验因本轮停止视觉探索，留待 Batch 18 完成。
- 最近查询只保存检索条件，不自动恢复已离开的旧任务。
- 构建产物不提交，FastAPI 只有在 `npm run build` 后才能服务生产 SPA。
