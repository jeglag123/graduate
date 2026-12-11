# Batch 18 最终验收记录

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
npm install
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

## 最终审查入口

总调度员应统一启动最多两个独立审查/测试智能体：

1. 代码/数据审查：任务拆分兼容、结构化错误、持久化、测试覆盖；
2. 端到端运行/视觉审查：三视口、六视图、抽屉、导出、demo、错误态和 768px 补齐。

本文档不代表最终审查已完成。
