# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 27 已完成上游限流可靠性、来源配置和真实四源小样本验收，基线 `736b541`。
- FastAPI 健康版本为 `batch-27`，前端包版本为 `0.27.0`。
- 正式后端运行在 `http://127.0.0.1:8000`，Uvicorn PID `17008`；5173 与 8043 均未监听。
- 服务端已配置 `OPENALEX_MAILTO`，并通过 `NO_PROXY` 绕过系统代理访问学术 API；邮箱不出现在公开能力响应、任务文件或前端。
- 后端 634 passed；前端 49 passed；typecheck、build、compileall 和 diff check 按 Batch 27 收尾结果执行。
- 正式浏览器真实任务 `7afc63d554654dafbaac78bcec4534fa`：Crossref/OpenAlex/arXiv 成功，S2 429；任务 `partial`，14 篇去重论文。
- 页面确认“部分来源完成”“上游限流”“重试失败来源”可见，没有整页“检索失败”。
- 最终代码与文档提交后应保持工作树干净；未执行 `git push`。

## 正式入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:S2_API_KEY = "..." # 可选
$env:NO_PROXY = "api.openalex.org,api.crossref.org,api.semanticscholar.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

最终入口：

- `http://127.0.0.1:8000`

脚本只复用 `service=wenmai-api`、`runtime=production`、`version=batch-27` 的后端。端口被其他服务占用时拒绝覆盖。

仅开发时使用 Vite：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -Dev -SkipInstall
```

Vite `http://127.0.0.1:5173` 不是最终入口。

## 来源配置

- OpenAlex：
  - `OPENALEX_MAILTO` 设置后请求携带 `mailto` 参数，所有请求使用稳定 `Wenmai-Research-Atlas/0.27` User-Agent；
  - `GET /api/capabilities` 只返回 `openalex_mailto_configured`，不返回值本身；
  - Windows 系统代理可能把 OpenAlex 路由到已耗尽额度的出口。Batch 27 实测代理路径返回 `429 Retry-After=40902`，`NO_PROXY` 绕过该代理后返回 200。
- Semantic Scholar：
  - `S2_API_KEY` 可选，配置后能力接口返回 `semantic_scholar_key_configured=true`；
  - 匿名模式推荐每源 20 条；
  - 429 优先 `Retry-After`，否则使用抖动退避并自动重试一次。

不要把真实邮箱或 Key 写入仓库、任务 JSON、日志或前端。

## Batch 27 真实证据

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26a2e-68cb-7110-8bc3-9d7c02d4c878\batch27-live\
```

- `live-search-report.json`：四源逐项状态、错误码、耗时、能力状态和浏览器文案检查。
- `software-testing-2021-2026.png`：正式 8000 页面的部分完成、限流徽标、配置提示和重试按钮。

真实结果：

| 来源 | 状态 | 抓取 | 说明 |
|---|---|---:|---|
| Crossref | success | 5 | 约 1.18 ms |
| OpenAlex | success | 5 | 约 2,447 ms |
| Semantic Scholar | failed | 0 | `rate_limited`，`retryable=true`，约 1,796 ms |
| arXiv | success | 5 | 约 0.90 ms |

S2 直连和代理路径均返回 429，且没有 `Retry-After`。系统完成一次自动重试后保留结构化限流状态，没有伪报成功。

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

该假服务保留 OpenAlex 调用计数；重复运行完整矩阵前应重启 8043。

## Batch 28 交接

下一阶段优先实现“新兴方向与相关论文推荐”：

1. 从趋势增长率、关键词图中心性、引用覆盖和代表论文生成可解释方向卡片。
2. 明确区分关键词热度、增长信号和引用证据不足，避免把启发式线索写成研究空白。
3. 支持从方向卡片直接筛选相关论文，并展示代表性论文、年份窗口和证据强度。
4. 若获得 `S2_API_KEY`，复验同一 `software testing` 小样本在匿名/认证模式下的覆盖、延迟和推荐稳定性。
5. 保留 S2 429 真实证据，不把认证额度改善或真实成功率写成未经验证的结论。

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md`、`doc/CODE_AUDIT.md` 和本断点。
3. 检查 8000/5173/8043 的 health 与监听进程命令，确认只有 8000 正式服务，且命令不含 `acceptance_server`。
4. 设置来源环境变量后运行 `.\start.ps1 -SkipInstall`。
5. 运行完整 Python/前端验证；真实 API 使用 `npm run acceptance:live-search`。
