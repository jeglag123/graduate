# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 24 最终审查问题修复已完成，基线 `d1c2ba2`。
- FastAPI 健康版本为 `batch-24`，前端包版本为 `0.24.0`。
- 后端 609 passed；前端 39 passed；typecheck、build、compileall、pyflakes、vulture 和 diff check 通过。
- FastAPI 与 Vite 两个入口各完成 46 项浏览器检查、40 次截图断言（38 个唯一 PNG），三视口 DOM 扫描和 SVG 触控检查通过。
- 最新代码与文档提交后应保持工作树干净；未执行 `git push`。

## 验收入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
python scripts\batch23_acceptance_server.py --port 8043

cd frontend
$env:WENMAI_HEADLESS='true'
$env:WENMAI_ACCEPTANCE_URL='http://127.0.0.1:8043'
npm run acceptance:browser
```

FastAPI 生产入口：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
python scripts\batch23_acceptance_server.py --port 8000
```

Vite 开发入口：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code\frontend"
npm run dev
```

- FastAPI / 生产构建：`http://127.0.0.1:8000`
- Vite：`http://127.0.0.1:5173`

## 证据目录

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a2695e-9565-79b3-ad0e-d2bb27458dcc\batch24\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a2695e-9565-79b3-ad0e-d2bb27458dcc\batch24-vite\
```

## 下次恢复

1. 运行 `git status --short --branch` 与 `git log -5 --oneline`。
2. 读取 `doc/BATCH_STATUS.md`、`doc/FINAL_ACCEPTANCE.md` 和 `doc/CODE_AUDIT.md`。
3. 运行完整 Python/前端验证。
4. 如需复验浏览器，使用上面的假 fetcher 服务与 `npm run acceptance:browser`。
5. 真实外部学术 API 仍受当前网络限制，需在非受限网络单独复验。
