# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 已完成并提交

- Batch 19：数据质量门、作者补全、来源耗时与 Semantic Scholar 重试，提交 `4f0d0d1`
- Batch 20：Recharts 视觉统一、d3-force 网络图、边筛选与交互，提交 `4265f7a`
- Batch 21：作者空白移除、元数据完整度、论文筛选排序、作者/期刊排行，提交 `76deb2f`
- Batch 22：失败来源重试、分享链接与视图恢复、图表 CSV、低质量记录开关，提交 `95a320f`, `8407053` + 文档收尾提交
- Batch 23：集成、代码审计、浏览器/API 矩阵和全量验证，实现提交 `007c9fa` + 文档收尾提交

## 当前断点

- Batch 1-23 已完成，`doc/BATCH_STATUS.md` 中 Batch 23 为 DONE。
- 前端包版本 `0.23.0`，FastAPI 健康版本 `batch-23`。
- 最终验证：前端 32 passed，后端 585 passed，typecheck/build/compileall/diff 均通过。
- Batch 23 浏览器验收 42 项检查、35 次截图断言通过，截图和报告位于：
  `C:\Users\JJ\.codex\visualizations\2026\12\12\01a2691f-4e61-7881-aafc-2484fd0be035\batch23\`
- 尚未创建两个最终审查智能体；由总调度员统一创建。
- 尚未执行 `git push`，远端仍停在 `12ad9f6`。

## 下次恢复要求

1. 先运行 `git status --short --branch` 和 `git log --oneline -8`，确认文档收尾提交存在且工作树干净。
2. 读取本文件、`doc/BATCH_STATUS.md`、`doc/CODE_AUDIT.md` 和 `doc/FINAL_ACCEPTANCE.md`。
3. 总调度员启动两个独立最终审查：
   - 代码与数据审查；
   - 端到端运行与视觉验收。
4. 统一修复 Critical/Important 后重新运行：
   - `npm test`
   - `npm run typecheck`
   - `npm run build`
   - `python -m pytest`
   - `python -m compileall src web app.py`
   - `git diff --check`
5. 以假 fetcher 重跑 Batch 23 浏览器矩阵，确认三视口截图与 DOM 报告仍通过。
6. 全部审查和修复完成后，才由总调度员执行一次 `git push`。

## 验收入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
python scripts\batch23_acceptance_server.py --port 8043

cd frontend
npm run acceptance:browser
```

主界面启动：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -SkipInstall
```

- React：`http://127.0.0.1:5173`
- FastAPI：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

## 真实联网限制

真实外部学术 API 仍需非受限网络复验。Batch 23 的部分失败、重试合并和分享恢复使用注入假 fetcher；不得把该结果表述为真实 Crossref/OpenAlex/Semantic Scholar/arXiv 联网成功。
