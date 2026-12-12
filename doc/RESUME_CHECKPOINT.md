# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 已完成并提交

- Batch 19：数据质量门、作者补全、来源耗时与 Semantic Scholar 重试，提交 `4f0d0d1`
- Batch 20：Recharts 视觉统一、d3-force 网络图、边筛选与交互，提交 `4265f7a`
- Batch 21：作者空白移除、元数据完整度、论文筛选排序、作者/期刊排行，提交 `76deb2f`
- Batch 22：失败来源重试、分享链接与视图恢复、图表 CSV、低质量记录开关，提交 `95a320f`, `8407053` + 文档收尾提交

## 当前断点

- Batch 22 已完成并通过全量验证，状态见 `doc/BATCH_STATUS.md`。
- 下一批为 Batch 23：集成、性能、浏览器矩阵验收、代码清理和最终双智能体审查。
- 尚未执行 `git push`，GitHub 远端仍停在 `12ad9f6`。

## 下次恢复要求

1. 先读取本文件和 `doc/OPTIMIZATION_BATCH_PLAN_V2.md`。
2. 检查 `git status --short --branch` 和最近提交，确认 Batch 22 文档收尾提交存在且工作树干净。
3. 执行 Batch 23，不重新实现 Batch 19-22 已存在功能。
4. Batch 23 至少运行：
   - `npm test`
   - `npm run typecheck`
   - `npm run build`
   - `python -m pytest`
   - `python -m compileall src web app.py`
   - `git diff --check`
5. 完成 1440×900、768×1024、390×844 浏览器矩阵；复核 demo、部分失败、手工重试、分享刷新、CSV、作者/完整度筛选和网络图交互。
6. 代码清理后启动两个最终审查智能体，统一修复 Critical/Important 并重新验证。
7. 更新 `doc/BATCH_STATUS.md` 为 DONE，提交并保持工作树干净；全部完成后才执行一次 `git push`。

## 启动命令

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -SkipInstall
```

项目入口：

- React：`http://127.0.0.1:5173`
- FastAPI：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`
