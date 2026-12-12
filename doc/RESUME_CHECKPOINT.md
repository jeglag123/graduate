# 工作断点记录

**记录时间：** 2026-12-12（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 已完成并提交

- Batch 19：数据质量门、作者补全、来源耗时与 Semantic Scholar 重试，提交 `4f0d0d1`
- Batch 20：Recharts 视觉统一、d3-force 网络图、边筛选与交互，提交 `4265f7a`
- Batch 21：作者空白移除、元数据完整度、论文筛选排序、作者/期刊排行，提交 `76deb2f`

## 当前断点

- 正在执行 Batch 22：失败来源重试、分享链接、图表 CSV、低质量记录开关。
- Batch 22 开发智能体已被主动停止，未提交改动已保存为本地 WIP 检查点。
- 当前 WIP 可能尚未完成，不能视为通过测试或可交付。
- 尚未执行 `git push`，GitHub 远端仍停在 `12ad9f6`。

## Batch 22 WIP 中已出现的改动范围

- 后端任务模型、持久化、重试失败来源和执行器。
- `POST /api/jobs/{job_id}/retry-failed` 相关路由与测试。
- 分享分析链接、URL job 恢复和 localStorage 状态。
- 图表 CSV 下载按钮与序列化。
- `include_low_quality` 高级设置与请求参数。
- 前端任务状态、结果头、来源健康和相关 UI 文案。

## 下次恢复要求

1. 先读取本文件和 `doc/OPTIMIZATION_BATCH_PLAN_V2.md`。
2. 检查 `git status --short --branch` 和最近的 WIP 提交。
3. 检查 Batch 22 未完成/失败测试，不重新实现已存在代码。
4. 完成 Batch 22 后运行：
   - `npm test`
   - `npm run typecheck`
   - `npm run build`
   - `python -m pytest`
   - `python -m compileall src web app.py`
   - `git diff --check`
5. 更新 `doc/BATCH_STATUS.md` 为 DONE，提交并保持工作树干净。
6. 继续 Batch 23：集成、浏览器验收、代码清理和最终双智能体审查。
7. 全部完成后才执行一次 `git push`。

## 启动命令

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -SkipInstall
```

项目入口：

- React：`http://127.0.0.1:5173`
- FastAPI：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

