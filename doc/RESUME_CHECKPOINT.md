# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 26 已完成单端口生产运行与 1024/1160 分辨率 UI 修复，基线 `b97c801`。
- FastAPI 健康版本为 `batch-26`，前端包版本为 `0.26.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `49848`；5173 与 8043 均已停止。
- 后端 626 passed；前端 47 passed；typecheck、build、compileall 和 diff check 按 Batch 26 收尾结果执行。
- 单端口离线 demo 任务 `5ed692daed314d6b88a0ee5dbbcc0c53` 完成六视图、深链刷新和 CSV 下载。
- 受控假 fetcher 部分任务 `00739cd07a8c42c684f91441efb9f230` 为 Crossref 成功、OpenAlex `rate_limited`，页面显示“部分来源完成”与“上游限流，稍后可重试”。
- 最终代码与文档提交后应保持工作树干净；未执行 `git push`。

## 正式入口

默认单端口生产模式：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -SkipInstall
```

最终入口：

- `http://127.0.0.1:8000`

脚本会在构建缺失或源文件更新时自动 build，只复用 `service=wenmai-api`、`runtime=production`、`version=batch-26` 的后端。端口被其他服务占用时拒绝覆盖。

仅开发时使用 Vite；它不是最终入口：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -Dev -SkipInstall
```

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

该假服务保留 OpenAlex 调用计数；重复运行完整矩阵前应重启 8043，避免首次失败场景被上一轮调用状态改成成功。

## Batch 26 浏览器证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a269fc-ac4a-7342-9187-dece343dd801\batch26\
```

- `1160x800-overview.png`：103,036 bytes。
- `1024x768-overview.png`：94,156 bytes。
- 六档视口 × 六视图共 36 项布局检查，Tab 顶部偏差均为 0，页面横向溢出、头部按钮重叠、区块越界均为 0。
- `controlled\1440x900-partial-retry.png` 显示“部分来源完成”“上游限流，稍后可重试”和“重试失败来源”。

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
3. 检查 8000/5173/8043 的 health 与监听进程命令，确认只有 8000 正式服务，且命令不含 `acceptance_server`。
4. 运行完整 Python/前端验证。
5. 如需失败恢复浏览器矩阵，使用 8043 假 fetcher；如需真实 API 验证，使用 `acceptance:live-search`。
