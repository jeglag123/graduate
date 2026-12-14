# 最终验收记录

**当前产品验收基线：** Batch 32，代码基线 `2e2e475`（A0 提交，产品代码沿用 `dde8c2d`）

**当前文档批次：** A1 文档整合、归档、链接修复和状态收口

**更新日期：** 2026-12-14

## 1. 适用范围

本文件只保留当前产品最终验收事实、固定入口、有效任务号、自动化结果、浏览器矩阵和证据边界。A1 没有修改产品代码，没有重新执行真实外部检索，也没有重跑浏览器矩阵；下列产品证据来自 Batch 32 的既有可复查记录。

早期 Batch 18-31 的详细过程、命令、失败记录和任务号已迁入 [最终验收历史](archive/history/FINAL_ACCEPTANCE_BATCH_HISTORY.md)。Batch 1-32 的执行时间线、提交哈希和逐批证据保留在 [Batch 执行历史](archive/history/BATCH_STATUS.md)。

## 2. 固定入口与身份

正式入口：

```text
http://127.0.0.1:8000
```

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

- `5173` 只用于显式 Vite 热更新。
- `8043` 只用于隔离假 fetcher 验收。
- `/api/health` 必须返回 `ok / wenmai-api / production`，并带匹配的版本号。
- React 构建产物与 `/api` 均由 FastAPI 8000 提供。
- 代码模块、接口、数据契约和全部运行命令见 [代码与运行说明](../code/README.md)。

## 3. 当前验收任务

| 类型 | 任务号 | 结果 |
|---|---|---|
| 正式 8000 demo | `e4e73579821b4d9bbc723fe98ca1446f` | 六档视口 × 六视图 36 项通过，7 张截图，控制台错误 0 |
| 真实三源 | `31d22e832be6446b850123879f72b7fe` | `software testing`，2021-2026，每源 20 条，`completed` |

真实三源结果：

| 来源 | 状态 | 抓取 | 耗时 |
|---|---|---:|---:|
| Crossref | success | 20 | 2.531 ms |
| OpenAlex | success | 20 | 10.291 ms |
| arXiv | success | 20 | 2.577 ms |

- 60 条记录去重为 48 篇。
- 论文首屏 20/48，页大小 50 可切换；关键词 30/200；核心论文 6/48。
- 方向 6 个，覆盖 `emerging`、`bridging`、`foundational`，相关论文 30 条。
- 方向待办、论文范围、相关度排序和 390px 无横向溢出均通过。

## 4. 视口矩阵

| 视口 | 六视图结果 | 页面横向溢出 |
|---|---|---|
| `1440x900` | 6/6 通过 | 0 |
| `1280x800` | 6/6 通过 | 0 |
| `1160x800` | 6/6 通过 | 0 |
| `1024x768` | 6/6 通过 | 0 |
| `768x1024` | 6/6 通过 | 0 |
| `390x844` | 6/6 通过 | 0 |

矩阵覆盖概览、趋势、关键词、引用、选题、论文六视图。390px 页面 `scrollWidth == clientWidth == 390`，来源健康固定三行，六视图 Tab 保持单行滚动。

## 5. A1 自动化基线

2026-12-14 在 `2e2e475` 的干净工作树上执行：

| 命令 | 结果 | 耗时 |
|---|---|---:|
| `python -m pytest` | 577 passed，1 个既有 Starlette/httpx 警告 | 29.09 s |
| `npm test` | 69 passed，0 failed | 1.83 s |
| `npm run typecheck` | exit 0 | 0.80 s |
| `npm run build` | exit 0，2907 modules，构建后无跟踪文件变化 | 1.39 s |
| `python -m compileall src web app.py` | exit 0 | 0.11 s |
| `git diff --check` | exit 0 | 0.09 s |

A1 改后的完整结果、当前批次状态和交接块以 [项目当前状态](PROJECT_STATUS.md) 为准。

## 6. 证据

Batch 32 单端口 demo：

```text
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32\
```

Batch 32 真实检索：

```text
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32-live\
```

## 7. 验证边界

- A1 未重跑浏览器矩阵或真实外部 API，不把历史证据记作本批新结果。
- 外部 API 仍受网络、限流和字段漂移影响。
- 任务执行器仍为单进程线程池；多进程部署需要共享队列和跨进程锁。
- 公开结果只返回受控窗口，完整导出仍由后端报告完成。
- Semantic Scholar 已退役，只对旧任务保留只读兼容，不重新请求。
- A1 只做本地文档提交，不执行 push。
