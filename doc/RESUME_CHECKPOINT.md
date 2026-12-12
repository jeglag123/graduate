# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 25 已完成运行入口隔离与正式后端恢复，基线 `ec33b50`。
- FastAPI 健康版本为 `batch-25`，前端包版本为 `0.25.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `32532`；Vite 运行在 `http://127.0.0.1:5173`，PID `47444`。
- 后端 622 passed；前端 43 passed；typecheck、build、compileall、pyflakes、vulture 和 diff check 按 Batch 25 收尾结果执行。
- 真实浏览器检索任务 `7b8c01f33d8042cf990489d24213ff29` 为 `partial`：Crossref/arXiv 各 5 条，OpenAlex/Semantic Scholar 为 `rate_limited`，去重后 10 篇。
- 最终代码与文档提交后应保持工作树干净；未执行 `git push`。

## 正式入口

只启动后端：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start-backend.ps1
```

开发模式：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -SkipInstall
```

- FastAPI：`http://127.0.0.1:8000`
- Vite：`http://127.0.0.1:5173`
- API 文档：`http://127.0.0.1:8000/docs`

启动脚本只复用 `service=wenmai-api`、`runtime=production`、`version=batch-25` 的后端。端口被其他服务占用时拒绝覆盖，并输出 PID/命令行。

## 假 fetcher 验收入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
python scripts\batch23_acceptance_server.py --port 8043

cd frontend
$env:WENMAI_HEADLESS='true'
$env:WENMAI_ACCEPTANCE_URL='http://127.0.0.1:8043'
npm run acceptance:browser
```

假 fetcher 服务禁止使用 8000/5173，必须使用 8043 或其他隔离高位端口。浏览器验收会先校验 `/api/health.runtime=acceptance`，不会把正式后端当作假服务。

## 真实浏览器检索

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code\frontend"
$env:WENMAI_HEADLESS='true'
npm run acceptance:live-search
```

证据目录：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a269df-250b-75f1-8edb-d312e18a26a6\batch25-live\
```

包含 `live-search-report.json` 和 `software-testing-2021-2026.png`。

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`doc/CODE_AUDIT.md` 和本断点。
3. 检查 8000/5173 的 health 与监听进程命令，确认 8000 不含 `acceptance_server`。
4. 运行完整 Python/前端验证。
5. 如需失败恢复浏览器矩阵，使用 8043 假 fetcher；如需真实 API 验证，使用 `acceptance:live-search`。
