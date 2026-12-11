# Batch 执行状态

**仓库：** `F:\vscode code\毕业设计\云端api选题`

**远端：** `https://github.com/jeglag123/graduate.git`

**计划：** `doc/DEVELOPMENT_BATCH_PLAN.md`

## 状态说明

- `PENDING`：尚未开始
- `IN_PROGRESS`：当前独立对话正在执行
- `BLOCKED`：外部条件阻断，已记录原因
- `DONE`：验证、Reviewer、提交和清理均完成

## 总览

| Batch | 范围 | 状态 | 提交 | 验证 |
|---|---|---|---|---|
| 1 | 工程骨架与统一模型 | DONE | `2cb1d77`, `9ff1fa3` | `python -m pytest` → 13 passed |
| 2 | Crossref Adapter 与缓存 | BLOCKED | `5492172` | `python -m pytest` → 35 passed；`python -m compileall src tests` → exit 0；双子代理 Reviewer 无法读取本地变更 |
| 3 | OpenAlex Adapter | PENDING | - | - |
| 4 | 字段归一化与作者对齐 | PENDING | - | - |
| 5 | 论文去重 | PENDING | - | - |
| 6 | Semantic Scholar Adapter | PENDING | - | - |
| 7 | arXiv Adapter | PENDING | - | - |
| 8 | 关键词与趋势分析 | PENDING | - | - |
| 9 | 关键词图与引用网络 | PENDING | - | - |
| 10 | 选题建议 | PENDING | - | - |
| 11 | Streamlit 主界面 | PENDING | - | - |
| 12 | 导出与全链路验收 | PENDING | - | - |

## 执行日志

按完成时间追加；不要删除历史失败或修复记录。

### Batch 1：工程骨架与统一数据模型

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `2cb1d77fc879524141162a7c467b1f9000dade5e`：新增工程骨架、五类统一模型、错误类型、缓存/输出占位、模型测试和 README。
- `9ff1fa3`：修复 Reviewer 发现的 `citation_count: null` 反序列化、缺失题名默认值和 README 命令块语言问题。

**验证命令与结果：**

```text
cd code
python -m pytest
13 passed in 0.13s

python -m compileall src tests
exit 0
```

**Reviewer 记录：**

已按要求只开启一次双子代理 Reviewer。Reviewer 未发现 Critical 问题；确认 Important 问题为 `citation_count: null` 被还原为 `None`、批次状态未记录。上述问题已在当前批次通过先写失败测试再修复的方式处理。Reviewer 提出的缺失题名默认值和 README 命令块语言问题也已在本批次内一并修复并重新验证。

**遗留项：**

- Crossref Adapter、缓存与重试由 Batch 2 实现。
- 本批次单元测试不访问真实网络；真实 API 验证不在 Batch 1 范围内。
- Streamlit 入口 `app.py` 属于 Batch 11，本批次未实现。


### Batch 2：Crossref Adapter、缓存与重试

**状态：** BLOCKED

**完成时间：** 2026-12-11

**提交：**

- `5492172`：实现可注入 `requests.Session` 的 Crossref Adapter、磁盘 JSON 响应缓存、429/5xx/超时有限重试、明确异常类型和 22 个离线测试。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_cache.py tests/test_crossref.py
22 passed

python -m pytest
35 passed

python -m compileall src tests
exit 0

git diff --check
exit 0
```

**Reviewer 记录：**

按批次要求只启动了一次双子代理 Reviewer（Reviewer A 与 Reviewer B）。两个进程均能创建并返回，但它们在本机执行只读 Git/文件读取命令时反复失败：`app runtime provisioning service is unavailable; refusing helper fallback`。Node、桌面控制和提权读取通道也返回同类宿主 runtime 阻断。两个 Reviewer 均明确报告“无法读取本地 diff，不能给出代码结论”。因此本批次不能声称 Reviewer 通过或 Batch 2 DONE。

**遗留项：**

- 在 Codex 宿主 runtime 恢复后，需要重新执行有效的双子代理 Reviewer；这是本批次未完成的验收条件。
- 本批次单元测试全部使用 fake session，不访问真实网络；真实 Crossref API 连通性验证未执行，留待总调度员在具备网络条件时手动验证。
- OpenAlex Adapter 属于 Batch 3，本批次未实现。

