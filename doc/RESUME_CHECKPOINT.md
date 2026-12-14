# 工作断点记录

**记录时间：** 2026-12-14（Asia/Shanghai）

**仓库：** `F:\vscode code\毕业设计\云端api选题`

## 当前断点

- Batch 32 已在提交 `dde8c2d` 完成独立验收和收尾。
- A00 治理修订已完成根宪法、子级 Agent 迁移、状态源、CHANGELOG、活跃路径和 `doc/DEVELOPMENT_WORKFLOW.md` 数据契约更新；完整验证与静态验收通过。
- A00 按 `docs: establish A00 project constitution` 单次本地提交，未执行 push；A0、`doc/DOC_INDEX.md`、`doc/archive/` 和 `thesis/` 均未提前创建。
- 阶段 A 当前批次和验证数字统一读取 `doc/PROJECT_STATUS.md`，本文件不复制测试数字。

## 下次恢复顺序

1. 运行 `git status --short --branch` 和 `git log -5 --oneline`，确认 A00 提交存在且工作树干净。
2. 读取根 `AGENT.md`、`doc/PROJECT_STATUS.md` 和当前任务卡。
3. 若 A00 已完成，由调度员新开独立对话执行 A0；A0 只允许新增 `doc/DOC_INDEX.md` 初稿。
4. A0 开始前重新运行根 AGENT 规定的完整基线，并把结果写入 `doc/PROJECT_STATUS.md`。

## 正式入口

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

正式入口：`http://127.0.0.1:8000`。5173 只用于显式开发热更新，8043 只用于隔离验收。

## 验证命令

```powershell
cd "code"
python -m pytest
python -m compileall src web app.py

cd "frontend"
npm test
npm run typecheck
npm run build

cd "../.."
git diff --check
git status --short --branch
```

## 证据入口

- 当前状态：`doc/PROJECT_STATUS.md`
- 最终验收：`doc/FINAL_ACCEPTANCE.md`
- 代码审计：`doc/CODE_AUDIT.md`
- 文档结构变更：`doc/CHANGELOG.md`
- Batch 历史：`doc/BATCH_STATUS.md`（A1 合并前只作历史记录）
