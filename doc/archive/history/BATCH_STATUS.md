# Batch 执行状态

**仓库：** `F:\vscode code\毕业设计\云端api选题`

**远端：** `https://github.com/jeglag123/graduate.git`

**计划：** `doc/archive/plans/OPTIMIZATION_BATCH_PLAN_V2.md`

## 状态说明

- `PENDING`：尚未开始
- `IN_PROGRESS`：当前独立对话正在执行
- `BLOCKED`：外部条件阻断，已记录原因
- `DONE`：批次实现、验证、自查、提交和清理均完成；Reviewer 按最终统一审查策略执行

## 总览

| Batch | 范围 | 状态 | 提交 | 验证 |
|---|---|---|---|---|
| 1 | 工程骨架与统一模型 | DONE | `2cb1d77`, `9ff1fa3` | `python -m pytest` → 13 passed |
| 2 | Crossref Adapter 与缓存 | DONE | `5492172`, `b9e8458` | `python -m pytest` → 43 passed；`python -m compileall src tests` → exit 0；有效双子代理 Reviewer 完成且问题已修复 |
| 3 | OpenAlex Adapter | DONE | `012ccb7`, `58d4e56` | `python -m pytest` → 82 passed；`python -m compileall src tests` → exit 0；有效双子代理 Reviewer 完成且问题已修复 |
| 4 | 字段归一化与作者对齐 | DONE | `fc338ff` | `python -m pytest` → 125 passed；`python -m compileall src tests` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 5 | 论文去重 | DONE | `5e87ec9` | `python -m pytest` → 157 passed；`python -m compileall src tests` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 6 | Semantic Scholar Adapter | DONE | `ff74f33` | `python -m pytest` → 221 passed；`python -m compileall src tests` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 7 | arXiv Adapter | DONE | `63d06bd` | `python -m pytest` → 286 passed；`python -m compileall src tests` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 8 | 关键词与趋势分析 | DONE | `936c128` | `python -m pytest` → 331 passed；`python -m compileall src tests` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 9 | 关键词图与引用网络 | DONE | `14c2844` | `python -m pytest` → 364 passed；`python -m compileall src tests` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 10 | 选题建议 | DONE | `a56d8aa`, `033f0cd` | `python -m pytest` → 399 passed；`python -m compileall src tests` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 11 | Streamlit 主界面 | DONE | `775b0a0` | `python -m pytest` → 441 passed；`python -m compileall src app.py` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 12 | 导出与全链路验收 | DONE | `2a919ea` + 状态收尾提交 | `python -m pytest` → 457 passed；`python -m compileall src app.py` → exit 0；`git diff --check` → exit 0；health → 200 ok |
| 13 | 缓存、来源状态与趋势正确性 | DONE | `d0db576`, `5086f56` + 状态收尾提交 | `python -m pytest` → 492 passed；`python -m compileall src app.py` → exit 0；`git diff --check` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 14 | Adapter、Pipeline 与引用口径 | DONE | `690f593`, `eec1bb5`, `69e8d96`, `fc547da` + 状态收尾提交 | `python -m pytest` → 527 passed；`python -m compileall src app.py` → exit 0；`git diff --check` → exit 0；一次双子代理 Reviewer 完成且问题已修复 |
| 15 | FastAPI 后端、任务与离线演示 | DONE | `a7b4f52` + 状态收尾提交 | `python -m pytest` → 546 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0 |
| 16 | React 工作台与设计系统 | DONE | `993a81c` + 状态收尾提交 | `npm run typecheck` → exit 0；`npm run build` → exit 0；`python -m pytest` → 551 passed；`python -m compileall src web app.py` → exit 0 |
| 17 | Recharts 分析视图与导出 | DONE | 本批次提交 | `npm run typecheck` → exit 0；`npm run build` → exit 0；`python -m pytest` → 553 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0 |
| 18 | 全链路验收与最终交付 | DONE | 本批次提交 | `npm run typecheck` → exit 0；`npm run build` → exit 0；`python -m pytest` → 555 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0 |
| 19 | 数据质量、作者补全与来源可靠性 | DONE | 本批次提交 | `npm test` → 9 passed；`npm run typecheck` → exit 0；`npm run build` → exit 0；`python -m pytest` → 578 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0 |
| 20 | 图表与交互网络图升级 | DONE | 本批次提交 | `npm test` → 15 passed；`npm run typecheck` → exit 0；`npm run build` → exit 0；`python -m pytest` → 578 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0；1440/390 关键词与引用截图完成 |
| 21 | 论文、作者与元数据呈现 | DONE | 本批次提交 | `npm test` → 22 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 578 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0；1440/390 论文视图截图完成 |
| 22 | 失败重试与实用功能拓展 | DONE | `95a320f`, `8407053` + 文档收尾提交 | `npm test` → 29 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 584 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0；刷新与分享链接浏览器验收通过 |
| 23 | 集成、性能与最终交付 | DONE | `007c9fa` + 文档收尾提交 | `npm test` → 32 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 585 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0；三视口浏览器/API 矩阵与截图通过 |
| Final Repair | 最终统一修复与回归 | DONE | 本修复提交 | `npm test` → 9 passed；`npm run typecheck` → exit 0；`npm run build` → exit 0；`python -m pytest` → 567 passed；`python -m compileall src web app.py` → exit 0；`git diff --check` → exit 0 |
| 24 | 最终审查问题修复与重新验收 | DONE | 本批提交 | `npm test` → 39 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 609 passed；`python -m compileall src web app.py` → exit 0；FastAPI/Vite 双入口各 46 项检查、40 次截图断言通过 |
| 25 | 运行入口隔离与正式后端恢复 | DONE | 本批提交 | `npm test` → 43 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 622 passed；真实浏览器四源小样本任务 `partial`；`compileall`、`git diff --check` → exit 0 |
| 26 | 单端口生产运行与分辨率 UI 修复 | DONE | 本批提交 | `npm test` → 47 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 626 passed；单端口六档视口 × 六视图矩阵通过；`compileall`、`git diff --check` → exit 0 |
| 27 | 上游限流可靠性、来源配置与真实小样本验收 | DONE | 本批提交 | `npm test` → 49 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 634 passed；正式 8000 真实四源小样本 `partial`；`compileall`、`git diff --check` → exit 0 |
| 28 | 新兴方向、交叉方向与相关论文推荐 | DONE | 本批提交 | `npm test` → 51 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 640 passed；demo 与正式 8000 真实小样本方向/相关论文/论文范围验收通过；`compileall`、`git diff --check` → exit 0 |
| 29 | 移除 Semantic Scholar，保留三源运行 | DONE | 本批提交 | `npm test` → 54 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 563 passed；正式 8000 真实三源任务 `completed`；六档视口 × 六视图通过；`compileall`、`pyflakes`、`vulture`、`git diff --check` → exit 0 |
| 30 | 最终审查遗留修复（三源版本） | DONE | 本批提交 | `npm test` → 55 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 575 passed；正式 8000 真实三源任务 `completed`；六档视口 × 六视图、隔离重试矩阵 40 截图断言通过；`compileall`、`pyflakes`、`vulture`、`git diff --check` → exit 0 |
| 31 | 结果分页、方向待办与关键词相关论文 | DONE | 本批提交 | `npm test` → 64 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 575 passed；正式 8000 真实三源 20/20/20，48 篇；五档视口、分页、待办刷新、相关度排序通过；`compileall`、`git diff --check` → exit 0 |
| 32 | 最终审查遗留修复与冗余审计 | DONE | 本批提交 | `npm test` → 69 passed；`npm run typecheck`、`npm run build` → exit 0；`python -m pytest` → 577 passed；正式 8000 真实三源 20/20/20，48 篇；36 项视口检查、7 张截图、零控制台错误；`compileall`、`pyflakes`、`vulture`、`git diff --check` → exit 0 |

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

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `5492172`：实现可注入 `requests.Session` 的 Crossref Adapter、磁盘 JSON 响应缓存、429/5xx/超时有限重试、明确异常类型和 22 个离线测试。
- `b9e8458`：修复有效双子代理 Reviewer 发现的缓存原子写入、无效 schema 缓存污染、无 DOI 稳定 ID、年份/被引数类型校验和 429 `Retry-After` 问题。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_cache.py tests/test_crossref.py
30 passed

python -m pytest
43 passed

python -m compileall src tests
exit 0

git diff --check
exit 0
```

**Reviewer 记录：**

本批次只开启过一次双子代理 Reviewer。首轮进程因宿主 runtime 故障无法读取本地变更，已如实记录为 BLOCKED。随后总调度员在宿主 runtime 恢复通道中完成有效双子 Reviewer：Reviewer A 无 findings；Reviewer B 发现两个 Important 问题（缓存非原子写入、HTTP 200 但 Crossref schema 无效会长期污染缓存），并建议修复无 DOI 稳定 ID、年份/被引数类型校验和 429 `Retry-After`。按后续指令未再开启新的 Reviewer，上述问题均以失败测试先行的方式在当前批次修复并重新验证。

**遗留项：**

- 本批次单元测试全部使用 fake session，不访问真实网络；真实 Crossref API 连通性验证未执行，留待总调度员在具备网络条件时手动验证。
- OpenAlex Adapter 属于 Batch 3，本批次未实现。
- Reviewer A/B 的已报告问题均已处理，无本批次遗留缺陷。


### Batch 3：OpenAlex Adapter

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `012ccb7e5dfa82deed558e1e27a7e5080a30d0fe`：实现可注入 `requests.Session` 的 OpenAlex Adapter、cursor 分页、每页 200 条上限、总数量截断、429/5xx/超时有限重试、磁盘 JSON 缓存、字段映射和 29 个离线测试。
- `58d4e56cebc1bc7b568883fdf797a7c37fd2ca6a`：修复有效双子代理 Reviewer 发现的分页元数据校验、空页继续游标、无 DOI 时未优先使用 OpenAlex work ID、非法 JSON缓存防护、布尔数值参数、每页缓存回放测试缺口等问题。

**验证命令与结果：**

```text
cd code
python -m pytest
82 passed in 0.35s

python -m compileall src tests
exit 0

git diff --check
exit 0
```

**Reviewer 记录：**

本批次只在最后开启过一次有效双子代理 Reviewer。Reviewer A 发现分页元数据校验不足、空页携带新游标可能导致无进展请求、无 DOI 记录应优先使用 OpenAlex work ID，并建议补充非法 JSON、布尔数值参数和分页缓存回放测试。Reviewer B 独立发现分页元数据会污染缓存、空页携带新游标可能循环、批次状态未记录，并建议补充每页缓存回放测试。两个 Reviewer 均未发现 Critical 问题。上述代码问题已按失败测试先行的方式在 `58d4e56` 修复并重新验证；批次状态记录由本条文档更新完成。未开启第二次 Reviewer。

**遗留项：**

- 本批次单元测试全部使用 fake session 和本地临时缓存，不访问真实网络；真实 OpenAlex API 连通性、真实限流时序和分页行为验证未执行，留待总调度员在具备网络条件时手动验证。
- `referenced_works` 与作者机构信息保留在 `Paper.raw` 中；引用网络构建属于 Batch 9，字段归一化和作者对齐属于 Batch 4。
- 本批次复用 Batch 2 的原子 `ResponseCache`，未发现需要修改 `code/src/utils/cache.py` 的问题。


### Batch 4：字段归一化与作者对齐

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `fc338ff544565406a019d6c039b69cfa5e86102f`：新增四个来源的 `normalize_paper` 字段映射、异常字段清洗、稳定 ID 和原始数据保留；新增保守的 `align_authors`、疑似作者链接、确定性的作者元数据；为 `Author` 增加向后兼容的 `suspected_author_ids` 字段；新增 43 个离线测试。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_normalize.py -q
28 passed in 0.17s

python -m pytest tests/test_author_align.py -q
13 passed in 0.15s

python -m pytest
125 passed in 0.38s

python -m compileall src tests
exit 0

git diff --check
exit 0

git diff --cached --check
exit 0
```

**Reviewer 记录：**

本批次只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现 Critical 问题。

- Reviewer A 发现：主关键词列表为空时不会回退到备用关键词字段；无 DOI 的 arXiv ID 会保留版本号或截断旧式 ID；Crossref `publisher` 被错误映射为 `venue`；OpenAlex `raw_affiliation_strings` 未被作者对齐使用；已知机构不同但姓名相同的作者未被标记疑似。
- Reviewer B 发现：以数字开头但不可解析的年份字符串会被部分接受；同一论文内缺失机构的同名作者仍可能被合并；合并作者的元数据依赖输入顺序；`Smith, Alice` 这类姓名重排未标记疑似。

上述问题均按失败测试先行方式在当前批次修复，并重新运行聚焦测试和完整测试；未开启第二次 Reviewer。无未处理 Review finding。

**遗留项：**

- 论文去重、重复组和重复率报告属于 Batch 5，本批次未实现。
- Semantic Scholar 与 arXiv Adapter 属于 Batch 6、7；本批次只完成其字段归一化支持和离线测试，未请求真实 API。
- 四个来源的测试使用手写离线记录，不访问真实网络。真实 API 字段变化和连通性验证留给后续 Adapter/总体验证。
- 作者疑似链接通过 `Author.suspected_author_ids` 双向保存；后续展示和分析可在 Batch 10 或前端阶段消费。


### Batch 5：论文去重与质量报告

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `5e87ec9caeb1c6adf8194cd32e0aca02fb45e974`：新增保守论文去重、稳定重复组与疑似重复诊断；为 `Paper` 增加可追溯成员 ID 和来源记录；新增 32 个离线测试。

**目标：** 实现保守、可解释、可追溯的论文去重，并输出重复率与重复组。

**实现：**

- DOI 标准化后完全一致时优先合并，即使年份、题名或作者字段不一致。
- 无可靠 DOI 时，仅在同一已知年份下按规范化题名完全一致合并。
- 模糊题名仅在高度相似、年份相同且至少一名规范化作者一致时合并。
- 通用短题名要求作者确认；`+`、`#` 等有语义符号不会被删除，分卷、期号、数字差异不会进入模糊合并。
- 题名/年份桶存在多个 DOI 时，无 DOI 记录不会桥接任一 DOI 组，而是进入 `suspected_duplicate_groups`。
- 内部排序、代表选择和重复组输出均不受输入排列影响；代表优先选择有 DOI 的记录，再按稳定 ID 排序。
- `Paper` 新增向后兼容的 `merged_paper_ids` 与 `source_records`，合并结果保留全部来源、成员 ID、规范化记录与原始响应。
- `DeduplicateResult` 返回任务要求的六项字段，并额外返回带稳定 ID 和原因的 `suspected_duplicate_groups`。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_deduplicate.py -q
32 passed in 0.20s

python -m pytest
157 passed in 0.45s

python -m compileall src tests
exit 0

git diff --check
exit 0

git diff --cached --check
exit 0
```

**Reviewer 记录：**

本批次只在最后开启过一次双子代理 Reviewer。Reviewer A 发现 DOI 歧义可将无 DOI 记录任意归组、短题名与语义符号误合并、分卷/数字差异误合并、输出依赖输入排列，以及缺少单篇回归测试；Reviewer B 独立发现 DOI 歧义桥接、通用短题名、缺少疑似重复诊断、组合输入的来源记录可能丢失自身快照，以及模糊跨年份测试缺口。上述问题均先补失败测试再修复，并在当前提交中重新验证；未开启第二次 Reviewer。无未处理 Review finding。

**遗留项：**

- Batch 5 的单元测试全部为本地离线测试，不访问真实网络。
- 当前模糊匹配在同一年份、首题名词或作者候选桶内比较；极热作者的同年超大候选桶性能留待真实数据规模基准验证。
- Semantic Scholar Adapter 属于 Batch 6，本批次未实现。


### Batch 6：Semantic Scholar Adapter

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `ff74f3379d8ec5278c6905cb76c883b5f4205ca3`：新增 Semantic Scholar bulk search Adapter、按引用数降序检索、token 分页、年份过滤、数量截断、分页响应校验、有限重试、每页缓存和 64 个离线测试；同时从 `src.apis` 导出新接口。

**实现：**

- 使用 `paper/search/bulk` 与 `sort=citationCount:desc`，满足高被引检索目标；返回结果再按被引数和稳定 `paper_id` 做确定性排序。
- 使用 token 分页，不依赖 relevance search 的 1,000 条 offset 上限；支持超过 1,000 条的结果请求，并严格截断到 `limit`。
- `total` 和 `token` 为必填分页元数据；校验跨页 `total` 一致、已读条目不超过总数、最终页覆盖总数、空页不前进和重复 token。
- API Key 可选，仅作为 `x-api-key` 请求头发送，不进入缓存参数，不硬编码；空白 Key 视为未提供。
- 429、5xx 和超时使用有限重试；429 支持有上限的 `Retry-After`。400/422、401、403 给出明确且不重试的错误。
- 每个 token 页面独立缓存；非法 JSON、schema、分页或归一化失败只删除当前页缓存，后续请求可重新拉取并恢复。
- 复用 `normalize_paper`，保留作者、venue、citationCount、DOI/`paperId` 稳定 ID 和原始响应。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_semantic_scholar.py -q
64 passed

python -m pytest
221 passed

python -m compileall src tests
exit 0

git diff --check
exit 0

git diff --cached --check
exit 0
```

**Reviewer 记录：**

本批次只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现 Critical 问题。

- Reviewer A 发现缺少分页元数据时可能继续请求、原 relevance search 未满足高被引检索目标，以及 1,000 条 offset 上限未明确处理。
- Reviewer B 独立发现 `total`/`offset` 可缺失或为 null 时会被当作成功、矛盾总数未被拒绝，以及 API Key 位置参数和输入校验测试缺口。

上述问题均已先补失败测试再修复。实现最终切换到可排序的 bulk search 和 token 分页，要求并校验 `total`/`token`，补充重复 token、跨页总数变化、预污染缓存和超过 1,000 条分页测试；未开启第二次 Reviewer。无未处理 Review finding。

**真实 API 检查：**

- 手动请求 `paper/search/bulk` 成功，确认响应包含 `total`、`token`、`data`，且 `sort=citationCount:desc` 返回按引用数降序的数据。
- 后续 relevance search 排序探测遇到 HTTP 429；因此没有把完整真实 API 调用写成自动化验证，也不声称完成真实数据规模联调。

**遗留项：**

- 64 个 Batch 6 单元测试全部使用 fake session 和本地临时缓存，不访问真实网络。
- 真实 Semantic Scholar API 的完整分页、真实限流时序和大样本字段漂移验证未执行，留待总体验收阶段在具备 API Key 与网络条件时手动验证。
- arXiv Adapter 属于 Batch 7，本批次未实现。


### Batch 7：arXiv Adapter

**状态：** DONE

**完成时间：** 2026-12-11

**实现：**

- 新增可注入 `requests.Session` 的 arXiv Atom Adapter，使用 `xml.etree.ElementTree` 解析，不使用字符串切分。
- 正确映射 `title`、`summary`、`authors`、`published`、`id`、`categories`，并在存在扩展字段时解析 DOI 和 `journal_ref`。
- 无 DOI 记录保持 `doi=None`，复用统一归一化逻辑生成不带版本后缀的稳定 arXiv `paper_id`。
- 请求参数包含主题、`submittedDate` 年份范围和 `max_results`；`limit` 定义为最终返回数量上限，解析后再次按闭区间年份过滤并截断。
- 429、5xx 和超时使用有限指数退避重试；429 同时支持数值秒和 HTTP-date 形式的 `Retry-After`，并统一限制在 60 秒内。最终失败分别抛出 `RateLimitError`、`ApiRequestError` 和 `ApiTimeoutError`。
- 成功 XML 先写缓存再解析；空 feed 可缓存。XML 错误、Atom 命名空间错误、错误根节点、畸形 entry、非法 arXiv ID、非 RFC3339 日期和预污染缓存均给出 `SerializationError`，并删除当前缓存以便下一次重新请求。
- 每次解析记录 processed/retained/filtered 数量，避免空结果完全不可追溯。
- 新增本地 Atom fixture 和 65 个离线 Adapter 测试；所有测试使用 fake session，不访问真实网络。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_arxiv.py -q
65 passed

python -m pytest
286 passed

python -m compileall src tests
exit 0

git diff --check
exit 0
```

**Reviewer 记录：**

本批次只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现 Critical 问题。

- Reviewer A 发现：ISO week/compact 日期可被日期解析器接受但后续无法提取年份，造成静默丢弃；任意非空 `id` 可形成无效 arXiv `paper_id`；空结果缺少查询与过滤计数；`Retry-After` 不支持 HTTP-date。
- Reviewer B 独立发现：Atom 命名空间未严格校验，错误命名空间可被缓存为空结果；arXiv ID 和发布日期校验过宽。
- 上述 Important 问题均已先补失败测试再修复，并重新运行聚焦测试、完整测试、编译和差异检查；未开启第二次 Reviewer。
- Reviewer B 提出 `limit` 的“上限”与“目标数量”语义存在歧义，本批次按现有 Adapter 约定采用“最终返回数量上限”，未增加分页补齐逻辑。

**提交：**

- `63d06bd6f1a550fb3d15f555dc068cbf0f1d767d`：新增 arXiv Atom Adapter、本地 fixture、事务式缓存失败清理、严格 Atom/ID/日期校验、有限重试、HTTP-date `Retry-After`、解析计数日志和 65 个离线测试。

**遗留项：**

- Batch 7 单元测试全部使用 fake session 和本地 fixture，不访问真实网络；真实 arXiv API 连通性、真实限流时序和大样本字段漂移验证未执行。
- 关键词与趋势分析属于 Batch 8，本批次未实现。


### Batch 8：关键词抽取与年度趋势分析

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `936c12875d0be6822f9e04b387745e316701ae57`：新增可维护停用词与中式学术词典、关键词文本归一化、论文级词频去重、稳定排序、年度关键词频次、趋势阈值与不可解释数据分类，以及 45 个离线分析测试。

**实现：**

- 新增 `extract_keywords(papers, top_n=50) -> list[Keyword]`，从论文自带关键词、题名和摘要抽取词项。
- 关键词采用 Unicode NFKC、大小写折叠、HTML 清理和标点分隔；英文使用保守复数/拼写映射，中文使用可维护词典做确定性最长匹配。
- 同一论文在关键词、题名、摘要或重复输入记录中多次出现同一词项时，只计一次；缺失年份保留论文 ID，但不生成 0 年频次。
- 英文/中文停用词、中文分词词项和常见词形映射分别维护在 `src/analysis/stopwords.py`，便于后续人工扩充。
- `extract_keywords` 按年度文档频次、论文覆盖数和词项字典序稳定排序；`top_n` 只截断返回结果，不改变词频、关联论文或增长率。
- 新增 `analyze_trends(papers, keywords) -> TrendReport`，统计已有年份的论文数量，排除重复论文 ID，并对没有有效年份的记录保持缺失语义。
- 趋势使用最近两个有观测的年份计算 `(recent - previous) / previous`；至少需要两个有效观测年份且基期频次为正，否则进入 `insufficient_data_keywords`。
- 分类阈值为 `growth_rate > 0.10` 时 rising、`growth_rate < -0.10` 时 declining，闭区间 `[-0.10, 0.10]` 为 stable；阈值通过 `TrendThresholds` 随报告返回。
- 重复归一化 Keyword 记录先按论文 ID 与频次签名去重；能从 `papers` 推断论文年份时按论文身份合并，无法推断年份时仅对不相交论文集合求和，重叠记录保守回退，避免重复来源放大统计。
- 无有效归一化词项（纯标点或仅停用词）不会进入趋势分类；单年、零基期、负频次和非法年份均不会崩溃或产生无限增长率。
- 现有 `Keyword` 模型的 `keyword_id / term / paper_ids / frequency_by_year / growth_rate` 已满足本批次接口，因此未改变模型 schema。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_keywords.py tests/test_trends.py -q
45 passed

python -m pytest
331 passed in 0.86s

python -m compileall src tests
exit 0

git diff --cached --check
exit 0
```

**Reviewer 记录：**

本批次只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现 Critical 问题，Reviewer 均为只读审查。

- Reviewer A 发现：重复 Keyword 使用 `max()` 会低估不相交论文记录的年度频次；`paper_ids` 仅按 casefold 排序时大小写并列不稳定；批次状态尚未记录。
- Reviewer B 发现：无标点中文文本会形成整段词项；宽泛复数规则会破坏 `bias`、`news`、`theses`、`axes`；纯标点或停用词可被当作趋势词；案例并列排序不稳定；批次状态尚未记录。
- Reviewer A 另指出 `get_stopwords(extra)` 虽暴露但未接入抽取接口，容易误导维护者。

上述 Important 与 Minor 问题均先补失败测试再修复：新增中文词典最长匹配、保守词形映射、无效词项过滤、论文身份感知的 Keyword 合并、完整字符串排序决胜和对应回归测试；移除了未接入的运行时 stopword 扩展接口。修复后重新运行聚焦测试、完整测试、编译和差异检查。未开启第二次 Reviewer，无未处理 Review finding。

**遗留项：**

- Batch 8 测试全部为本地离线测试，不访问真实学术 API 或真实文献样本；中文分词是领域词典最长匹配，不是通用中文 NLP 分词，未登录词和部分歧义仍可能造成词项粒度偏差。
- 关键词频次采用“论文是否包含该词”的文档频次，不统计同一论文内的原始重复出现次数；正式实验需用真实主题语料评估停用词与领域词典覆盖度。
- 关键词共现图与引用网络属于 Batch 9；可解释选题建议属于 Batch 10，本批次未实现。


### Batch 9：关键词共现图与引用网络

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `14c2844`：新增关键词共现图、论文引用图、图中心性指标与节点/边表导出，补充缺失引用 ID 容错、NetworkX/NumPy/SciPy 依赖和 33 个图相关离线测试。

**实现：**

- 新增 `build_keyword_graph(papers) -> nx.Graph`，复用 Batch 8 的稳定关键词抽取结果，返回无向加权图。
- 关键词节点保存 `keyword_id`、规范化词项、关联论文、年度频次和增长率；共现边保存关系类型、权重、共享论文 ID 和两端关键词 ID。
- 共现边权重定义为“同时包含两个关键词的去重论文数”。边由每篇论文内部的实际词项组合聚合，不对全局关键词做无条件两两比较。
- 图构建关闭 `extract_keywords` 的默认 50 项截断，`top_n=None` 返回全部词项；`top_n` 原接口和默认行为保持不变。
- 新增 `build_citation_graph(citations) -> nx.DiGraph`，按统一模型语义把引用边方向定义为“引用论文 -> 被引论文”，即 `target_paper_id -> source_paper_id`。
- 引用边保留原始 `source_paper_id`、`target_paper_id`、引用 ID、来源 API 和重复记录权重；重复边聚合但不丢来源，自环保留，缺失任一端点 ID 的记录不建边。
- `Citation` 的引用 ID 和两端论文 ID 允许为 `None`，`from_dict` 可容忍缺失引用 ID；来源 API 仍是必填 provenance，图构建器拒绝空来源。
- 新增 `compute_graph_metrics(graph) -> GraphMetrics`，计算度中心性和 PageRank，并返回节点数、边数、是否有向及是否因非法权重降级为无权 PageRank。
- PageRank 仅使用有限正权重。零值、负值、NaN、无穷和不可转换权重会确定性降级为无权 PageRank，并统一清理、归一化为有限值，避免零除和 NaN 输出。
- 新增 `graph_to_node_table` 与 `graph_to_edge_table`，输出按节点 ID 或端点稳定排序的表格行；无权边默认权重为 1，无向边端点采用规范顺序，嵌套属性使用深拷贝避免调用方修改原图。
- `src.analysis` 公开导出全部图接口；`requirements.txt` 增加 `networkx`、`numpy` 和 `scipy`，覆盖 PageRank 的运行依赖。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_graph.py tests/test_models.py tests/test_keywords.py -q
70 passed

python -m pytest
364 passed in 1.13s

python -m compileall src tests
exit 0

git diff --cached --check
exit 0
```

**Reviewer 记录：**

本批次只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现 Critical 问题。

- Reviewer A 发现：干净安装缺少 PageRank 所需的 NumPy/SciPy 依赖；正权重测试没有证明加权 PageRank 实际生效。
- Reviewer B 发现：引用边方向与统一模型“source 为被引、target 为引用”的语义相反，PageRank 会偏向引用者；空来源 provenance 被静默接受；关键词图默认静默截断到 50 项；导出表浅拷贝会别名修改原图；无向边表方向依赖插入顺序。

上述问题均先补失败测试再修复：补充 PageRank 运行依赖和加权排序断言；将引用边改为“引用论文 -> 被引论文”并保留原始端点属性；恢复来源必填；支持全量关键词构图并将共现聚合改为论文内组合；表格使用深拷贝；无向边导出采用规范端点顺序。修复后重新运行聚焦测试、完整测试、编译和差异检查。未开启第二次 Reviewer，无未处理 Review finding。

**遗留项：**

- Batch 9 的全部测试均为本地离线测试，不访问真实学术 API；Citation 的上游采集和归一化仍需由后续集成流程提供。
- 关键词图返回全部抽取词项，真实大规模语料的节点/边规模与前端渲染性能尚未做基准；当前仅验证 2,001 节点大度数图和 60 词项完整性。
- 图指标基于观测到的简单 `nx.Graph` / `nx.DiGraph`；`MultiGraph`、`MultiDiGraph` 和自定义图子类不在本批次契约内。
- 真实引用数据中的引用方向解释、API 字段漂移和自引规模需在完整数据链路中验证。
- 选题建议对图指标的消费属于 Batch 10；图可视化和完整图文件导出属于后续前端/导出批次，本批次未实现。


### Batch 10：可解释选题建议

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `a56d8aa16767ef6384d38af54fb2cbcd30359c74`：新增趋势、关键词图、引用图和代表论文驱动的可解释选题建议、数据就绪度说明、明示指标置信度、稳定排序和 23 个离线测试。
- `033f0cd242d62e0126d4fd20b8ea99c7aa11943e`：修复双子代理 Reviewer 发现的引用图失败关闭、趋势窗口与增长率矛盾、重复论文顺序依赖、无效 `top_n` 就绪文案、极端整数溢出和置信度指标审计问题，并补充回归测试。

**实现：**

- 新增 `recommend_topics(trend_report, keyword_graph, citation_graph, papers, top_n=5) -> list[TopicSuggestion]`。
- 新增 `explain_suggestion_readiness(...) -> list[str]`，明确说明论文数量、有效年份、关键词图、趋势窗口、代表论文、引用图、候选数量和 `top_n` 条件。
- `TopicSuggestion` 包含 `title`、`keywords`、`representative_paper_ids`、`trend_evidence`、`reason` 和 `confidence`，并由 `src.analysis` 公开导出。
- 数据充分时默认输出至少 3 条线索；论文不足、单篇论文、缺少年份、关键词图为空、趋势窗口不足、代表论文缺失或输入无法解释时返回空列表。
- 关键词趋势必须至少包含两个已观测年份，观测年份必须是输入论文年份的子集，基期频次必须为正，并与趋势报告中的增长率保持一致；单年、零基期、冲突年份和矛盾增长率不会生成建议。
- 引用图必须是 `networkx.DiGraph`；空 `DiGraph` 表示暂无引用关系并按零引用支持计算，错误类型或无向图会失败关闭并返回空列表。
- 关键词图使用 `compute_graph_metrics` 的度中心性；代表论文按引用图入度、论文引用数、年份和稳定 ID 选择。重复论文 ID 使用包含关键词签名的稳定决胜规则，不受输入顺序影响。
- 置信度被限制在 `[0, 1]`，只使用趋势总频次、报告增长率、关键词图度中心性和代表论文引用支持四项明示指标。当前权重为 `0.35 / 0.25 / 0.20 / 0.20`，并在理由文本中给出信号值、中心性原值和引用支持。
- 同一等价输入使用规范化词项、完整分数决胜和稳定论文 ID 排序；无效或并列分数不会造成随机输出。
- 不输出“自动发现研究空白”等结论，所有建议文本均定位为趋势线索和人工文献判断的辅助。

**验证命令与结果：**

```text
cd code
python -m pytest tests/test_topic_suggestion.py -q
35 passed

python -m pytest
399 passed in 1.16s

python -m compileall src tests
exit 0

git diff --cached --check
exit 0
```

**Reviewer 记录：**

本批次按要求只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现 Critical 问题。

- Reviewer A 发现：错误类型或无向引用图仍可生成建议；重复论文质量并列时代表论文受输入顺序影响；无效 `top_n` 的就绪文案与空返回矛盾；单年份频次可凭显式增长率生成趋势；超大整数指标可能溢出。
- Reviewer B 发现：趋势窗口和增长率必须由观测频次验证并与论文年份一致；畸形引用图必须独立测试失败关闭；置信度测试需证明四项指标分别贡献；理由文本需显示中心性和引用支持值；公开注解应为 `nx.DiGraph`；冲突重复论文需稳定决胜；无效 `top_n` 不得同时报告“数据满足”。
- 上述 Important 与 Minor 问题均先补失败测试再修复，覆盖引用图失败关闭、单年/冲突年份/矛盾增长率、重复记录重排、无效 `top_n`、超大整数、四项置信度指标单独贡献、公开类型注解和数值理由审计。
- 修复后重新运行聚焦测试、完整测试、编译和差异检查；未开启第二次 Reviewer，无未处理 Review finding。

**遗留项：**

- Batch 10 全部测试为本地合成数据测试，不访问真实学术 API；真实主题语料上的建议质量、置信度区分度和稳定性尚未做基准评估。
- 置信度是透明的启发式排序分数，不是统计概率，也未完成真实用户或专家标注校准；后续实验阶段应结合人工选题判断评估。
- 当前每条建议以单一规范化关键词为锚点，关键词图只用于中心性和代表论文支撑，不生成多词主题聚类。
- 选题建议的前端展示、报告导出和实时交互属于后续前端/导出批次，本批次未实现。
- 代表论文和引用支持依赖上游去重后的 `Paper` 数据与有效 `Citation` 图；上游字段漂移和真实引用覆盖率仍需在完整链路中验证。


### Batch 11：Streamlit 主界面

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `775b0a0cb3a3696f9948b20475c7448b767b9cbb`：新增多源聚合结果、逐源失败追踪、引用边提取、Plotly 图表、稳定 rerun 分析状态、Streamlit 检索工作台、响应式来源/趋势/关键词/引用/选题视图，以及 42 个 app helper、图表和 AppTest 测试。

**实现：**

- 新增 `fetch_papers(topic, start_year, end_year, sources, limit_per_source) -> MultiSourceFetchResult`，并行调用四个现有 Adapter，并保留逐源 `success`、`empty`、`failed`、异常类型和异常消息。
- 多源结果按请求来源顺序汇总；部分来源失败时继续对成功数据去重和分析，全部失败时返回可查询状态而不是把失败伪装成空结果。
- `MultiSourceFetchResult` 提供总记录数、去重数、重复率、成功/失败来源数、部分失败、全部失败和引用边数等派生统计。
- 从 Crossref `reference`、OpenAlex `referenced_works` 和支持时的 Semantic Scholar `references` 中提取可匹配到当前结果集的引用边；统一模型方向保持 `source_paper_id` 为被引论文、`target_paper_id` 为引用论文。
- 新增来源覆盖、年度趋势、关键词共现和引用网络 Plotly 图；图表包含标题、坐标轴、图例或交互说明，并在空数据时给出解释性注释。
- 关键词和引用网络限制显示规模；关键词图静态标签只显示高权重节点，其余节点保留悬停信息，避免 390px 窄屏标签密集重叠。
- Streamlit 首页是直接可操作的检索工作台，支持主题、年份、四个来源和每源数量的配置，不自动发起网络请求。
- 提供首屏空态、检索 loading、部分失败 warning、全部失败 error、成功空结果、分析组件失败和单图渲染失败隔离。
- `AnalysisBundle` 与构建逻辑放在稳定模块中，避免 Streamlit 重跑脚本时局部类身份变化导致 `session_state` 结果不可用。
- 部分分析组件失败时其他结果继续展示；图表工厂或 Plotly 渲染异常只影响当前图。
- 新增真实运行依赖 `streamlit`、`plotly`、`pandas`，并更新 `code/README.md` 的运行、测试、失败处理和已知限制。
- 将 `code/data/cache/` 与 `code/data/output/` 的运行产物加入 `.gitignore`，避免真实检索缓存污染工作树。

**验证命令与结果：**

```text
cd code
python -m pytest
441 passed in 4.68s

python -m compileall src app.py
exit 0

git diff --check
exit 0

git diff --cached --check
exit 0
```

**Streamlit、真实 API 与界面验证：**

- `streamlit run app.py` smoke test：`http://localhost:8501/_stcore/health` 返回 `200 ok`。
- 内置 `streamlit.testing.v1.AppTest` 覆盖首屏、部分来源失败、全部失败、成功空态、分析组件失败隔离、视图切换和单图表失败隔离；单元测试未访问真实网络。
- Codex 内置浏览器桌面视口 `1440×1000` 与移动视口 `390×844` 实际截图验证首屏非空、标题与控件不重叠、主题/年份/来源/数量控件可操作。
- 真实 API 验证：Crossref 与 Semantic Scholar 成功返回 6 篇去重论文，来源覆盖图、年度趋势、12 节点关键词图、引用空态和 5 条可解释选题线索均实际渲染。
- 真实部分失败验证：OpenAlex 返回持续 503、arXiv 超时，页面显示“部分来源失败”并继续展示成功来源分析。
- 沙箱网络阻断时实际触发 `WinError 10013`，页面显示全部来源失败、加载态和逐源简洁错误；全失败路径未伪造成功数据。
- 截图保存在 `C:\Users\JJ\.codex\visualizations\2026\12\11\01a2653c-33bb-79c0-bba9-b2f2e8fd34a0\`，包括桌面首屏、移动首屏、真实结果、来源图、趋势图、关键词图、引用空态、建议视图和全失败状态。
- Playwright 未安装且 npm 离线缓存中没有该包，因此没有执行或声称 Playwright 验证；浏览器验证使用可用的 Codex 内置浏览器完成。

**Reviewer 记录：**

本批次按要求只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现 Critical 问题。

- Reviewer A 发现：`doc/archive/history/BATCH_STATUS.md` 尚未记录 Batch 11 完成状态；引用排序在 ID 仅大小写不同时依赖输入顺序。另指出线程完成顺序测试原先没有真实延迟，以及 Semantic Scholar 默认请求字段不包含 references。
- Reviewer B 未发现 Critical、Important 或 Minor 功能缺陷；补充指出成功空态和部分分析组件失败缺少专门 AppTest 覆盖。
- 上述 Important 与 Minor 问题均在本批次修复：先补大小写并列失败测试并加入完整 ID 决胜；线程完成顺序测试改用同步事件；新增成功空态与单组件失败测试；最终补齐本状态记录。
- 修复后重新运行聚焦测试、完整测试、编译和差异检查；未开启第二次 Reviewer，无未处理 Review finding。

**遗留项：**

- Playwright 当前不可用；已完成内置浏览器桌面/移动真实截图，但未完成 Playwright 自动化视觉回归。
- `requirements.txt` 当前实际验证组合为 Streamlit 1.60.0、Plotly 6.9.0、pandas 3.0.3；声明的最低版本组合未逐项安装验证。
- 真实 API 可用性受外部限流、503 和超时影响；单次小样本已验证成功/部分失败/全失败语义，但尚未执行 3 个方向、每个 500–2000 篇的正式规模实验。
- 引用网络只能展示来源响应中可匹配到当前结果集的引用边；Semantic Scholar 当前默认字段不包含 references，因此其引用分支只在上游提供该字段时可用。
- 图表只展示有限数量的高权重节点和标签，完整节点/边统计仍保留在分析对象中；真实大图性能留待规模实验。
- Markdown/CSV 导出、离线端到端 fixture 和最终交付说明属于 Batch 12，本批次未提前实现。


### Batch 12：报告导出、全链路验收与交付

**状态：** DONE

**完成时间：** 2026-12-11

**提交：**

- `2a919ea`：新增 pipeline、Markdown/CSV 导出、本地 fixture、前端导出与响应式优化、导出失败态和来源状态测试，并更新交付文档。
- Batch 12 状态收尾提交：写入最终验证、Reviewer 结论和 Batch 12 完成状态。

**实现：**

- 新增 `src/pipeline.py`，提供 `run_pipeline(...) -> PipelineResult`，统一执行去重、引用重映射、关键词抽取、趋势分析、关键词图、引用图和选题建议。
- 新增 `src/utils/export.py`，提供 `export_report(result, format) -> Path`，支持 Markdown 与 CSV，其他格式抛出明确 `ValidationError`。
- 新增本地 fixture `tests/fixtures/sample_papers.json` 与 `tests/fixtures/sample_citations.json`，覆盖重复 DOI、四源记录、跨年趋势和可匹配引用边。
- Streamlit 工作台新增“导出 Markdown”和“导出 CSV”按钮，并优化表单层级、可自动换行的指标行、导出按钮组、间距和移动端布局。
- 导出报告的“来源覆盖”同时记录成功与空结果来源；空结果来源计为 0，不再从报告中消失。
- README 与项目状态文档已更新，包含安装、运行、测试、目录、三个研究方向演示和已知限制。

**验证命令与结果：**

```text
cd code
python -m pytest
457 passed

python -m compileall src app.py
exit 0

git diff --check
exit 0

git diff --cached --check
exit 0

streamlit run app.py --server.address 127.0.0.1 --server.port 8502
GET http://127.0.0.1:8502/_stcore/health
200 ok
```

**离线端到端与导出：**

- `tests/test_pipeline.py` 使用本地 fixture 完成一次端到端分析，验证 8 条原始记录、7 条去重记录、3 条可匹配引用边和至少 3 条可解释选题线索。
- `tests/test_export.py` 验证 Markdown 和 CSV 可重新读取，统计与 pipeline 结果一致；不支持格式给出明确错误。
- `tests/test_app_helpers.py` 验证 Streamlit 成功态提供 Markdown/CSV 导出按钮、部分分析失败时隐藏导出按钮、导出异常隔离和空来源导出元数据。

**真实 API 与截图记录：**

- Batch 11 已完成一次真实 Crossref/Semantic Scholar 小样本验证，本批未伪造新的真实 API 结果。
- 三个研究方向已在 README 中给出可复现入口：`software testing`、`microservice reliability`、`cloud native security`。
- 未执行三个方向的 500-2000 篇正式规模实验，真实限流、503 和超时仍是外部风险。
- Batch 12 新增截图二进制受当前会话限制无法稳定落盘；前端复核采用 AppTest、DOM 可见性与 Batch 11 已有截图，未伪造截图证据。

**Reviewer 记录：**

本批只在最后开启一次双子代理 Reviewer。两个 Reviewer 均未发现 Critical 问题。

- Reviewer A 发现导出会隐藏部分分析错误、失败来源可能从来源覆盖中消失，以及 Markdown 生成重复构建报告行。
- Reviewer B 发现空结果来源未进入导出覆盖、导出失败态缺少 AppTest、Batch 12 health smoke 未记录、DONE 状态过早、根 README 目录树不完整和 Python 版本未声明。
- 已修复：`PipelineResult` 增加来源状态/错误，导出 Markdown/CSV 记录成功、空结果和失败来源以及分析错误；UI 在任一 `AnalysisBundle.errors` 存在时阻止完整报告导出；新增部分分析失败与导出异常隔离测试；补齐 health、目录树和 Python 3.11+ 声明。
- 上述修复已重新运行聚焦测试和全量测试；未开启第二次 Reviewer。

**遗留项：**

- 真实 API 的完整三方向规模实验未执行，留待具备网络条件时由总调度员或后续验收补充。
- Batch 12 新截图未能落盘，已如实记录；不声称存在新的截图文件。
- 报告导出仅支持 Markdown 与 CSV，PDF 等格式仍为明确不支持。


### Batch 13：缓存、来源状态与趋势正确性

**状态：** DONE

**完成时间：** 2026-12-12

**提交：**

- `d0db576`：实现版本化 TTL 缓存、抓取时间与失效处理，四源 `force_refresh` 和空响应短 TTL，统一 Crossref/OpenAlex 归一化，修复来源错误列，加入 CAGR、比较窗口与 `emerging_keywords`，并修复 Batch 1/Batch 12 文档串位。
- `5086f56`：修复一次双子代理 Reviewer 发现的真实新兴词链路、`TrendReport` 位置参数兼容、下游建议/界面/导出、缓存并发删除、注入式刷新协议和损坏 UTF-8 缓存问题。
- Batch 13 状态收尾提交：写入最终验证、Reviewer 结论和 Batch 14 交接。

**实现：**

- `ResponseCache` 使用带 `schema`、`version`、`fetched_at`、`expires_at`、`ttl_seconds` 和 `payload` 的磁盘封装。默认 TTL 为 6 小时，空响应 TTL 为 15 分钟；过期、schema/version 不匹配、非法 JSON、非法 UTF-8 均视为未命中并安全失效。
- 旧的无版本 raw JSON 缓存不再返回，会删除并重新抓取。现有 Adapter 的 `cache.get(key)` 调用仍返回 payload，新增能力通过向后兼容的可选参数提供。
- 四个 Adapter 均支持 `force_refresh=True`，并按来源响应结构识别空页。`fetch_papers(..., force_refresh=True)` 会按可调用签名检测注入式 fetcher；支持该参数的 fetcher 收到 `True`，旧四参数协议会明确失败而不是静默忽略刷新。
- 缓存失效删除前校验同一文件代际，避免过期读者删除并发写入的新条目；原子替换和同进程删除/替换使用模块锁协调。
- Crossref 和 OpenAlex 复用 `normalize_paper`，年份 0、布尔年份、负数/异常数值、DOI/作者/venue 和关键词大小写与其他来源一致。新增四源字段一致性参数化测试。
- `TrendReport` 保留旧字段和旧位置参数顺序，新增字段追加到末尾。`emerging_keywords` 识别“关键词只在最新语料年份出现”的情况，并以紧邻的前一个语料观测年补 0 基期；比较规则明确记录在 `comparison_windows` 与 `zero_baseline_rule`。
- 增长口径使用最新两个观测年份之间的 CAGR，跨年缺口按实际年数收敛。零基期新兴词保留 `growth_rate=None`，不伪造无限增长。
- Streamlit 概览、趋势/关键词表、选题建议和 Markdown/CSV 导出均消费新兴分类和比较窗口；新兴词的增长信号明确标注为启发式选题信号，不是有限增长率或统计概率。
- 成功和空结果来源错误列为空，只有 `failed` 来源显示经过简化的可读错误。

**验证命令与结果：**

```text
cd code
python -m pytest
492 passed

python -m compileall src app.py
exit 0

git diff --check
exit 0
```

**Reviewer 记录：**

本批次按要求只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现未处理 Critical 问题。

- Reviewer A 发现真实抽取链路只含最新观测年时无法形成新兴词、注入式 fetcher 的 `force_refresh` 可能被丢弃、过期缓存删除存在并发覆盖竞态、`TrendReport` 新字段破坏旧位置参数，以及损坏 UTF-8 缓存未失效。
- Reviewer B 独立确认真实新兴词链路和旧位置参数兼容问题，并发现新兴词/比较窗口未进入选题建议、界面和导出；同时确认来源状态、四源归一化和空响应 TTL 方向正确。
- 上述 Critical/Important/Minor 问题均在 `5086f56` 中按失败测试先行修复。修复后重新运行全量测试、编译和差异检查；未开启第二次 Reviewer，无未处理 Review finding。

**遗留项：**

- 缓存 TTL 和空响应策略当前按本地磁盘缓存与进程内并发验证，未执行多进程共享缓存、真实限流或中断恢复测试。
- 旧缓存格式会一次性失效并触发重新请求；仓库未提供保留旧 raw 缓存的兼容迁移工具。
- 新兴词规则要求至少两个语料观测年，并以最新语料年份的前一个观测年为显式零基期；单年份语料仍无法区分首次出现与数据不足。
- 选题建议中的新兴词增长信号是透明启发式输入，不是概率或统计显著性结论。
- Crossref 分页、Semantic Scholar 主题相关性与 API Key 契约、Pipeline 逐源状态、Author/Venue 进入主结果和引用覆盖率属于 Batch 14，本批次未提前实现。
- 本批次未访问真实外部 API；真实 Crossref/OpenAlex/Semantic Scholar/arXiv 连通性、字段漂移和限流行为仍需在具备网络条件时验证。


### Batch 14：Adapter、Pipeline 与引用口径

**状态：** DONE

**开始时间：** 2026-12-12

**完成时间：** 2026-12-12

**提交：**

- `690f593`：实现 Semantic Scholar 相关度检索与 API Key、Crossref 分页、四源统一归一化、引用记录/唯一边数分离、未匹配诊断、pipeline 逐源状态、Author/Venue 主结果和关键词图规模统计。
- `eec1bb5`：收尾审查修复 Crossref 非 `ok` 响应误接受、Semantic Scholar 相关度分页越界请求、四源请求年份范围不一致，以及合并论文作者只取代表来源导致漏作者的问题。
- `69e8d96`：补齐 Crossref 分页契约测试。
- `fc547da`：按双子代理 Reviewer 结论修复 self-citation、Crossref 游标分页与空页处理、缓存同键并发和代际删除、Semantic Scholar `references.paperId`、跨来源作者/期刊归属、候选引用数、UI 引用诊断和多机构导出。
- Batch 14 状态收尾提交：写入最终验证、Reviewer 结论和 Batch 15 交接信息。

**实现：**

- Semantic Scholar 改用 relevance search，先按服务端主题相关度取回结果，再在结果内按引用数和稳定论文 ID 排序；相关度检索上限为 1,000 条，超过上限会在联网前明确失败，分页也不会越过相关度接口的 1,000 条窗口。
- Semantic Scholar 支持调用参数或服务端 `S2_API_KEY`，Key 不进入缓存键和请求参数；默认不请求嵌套 `references`，`include_references=True` 时才增加 `references.paperId`、`references.title`、`references.year`、`references.externalIds`，并在 README 中记录额外请求成本。
- Crossref 使用稳定 `cursor` 分页，单页最多 1,000 条且逐页缓存；校验顶层 `status=ok`、`rows`、`total-results`、空页、游标推进和跨页总量变化，最终按服务端 score 加论文 ID 稳定排序。
- 四个 Adapter 统一通过 `normalize_paper_for_year_range` 过滤缺失、无效或越界年份，并在联网前统一拒绝不在 1-9999 范围内的请求年份；关键词小写、来源列表和原始响应口径保持一致。
- Citation 提取新增 `CitationExtractionResult`，记录候选引用数、未匹配数和原因；self-citation 保留为有效 Citation 记录和图自环。
- `MultiSourceFetchResult` 与 `PipelineResult` 分开记录候选引用数、引用记录数、引用图唯一边数和未匹配原因，Streamlit 概览、引用视图及 Markdown/CSV 均消费这些口径。
- `run_pipeline` 接受 `source_results` 和外部未匹配引用原因，逐组件隔离分析异常；`PipelineResult` 保留来源 success/empty/failed、错误、作者、期刊和引用诊断。
- 新增保守的 `align_venues`，仅按标准化后完全一致的 venue 名称合并；作者和期刊均从 `source_records` 的 raw/source 对提取归属，不再把合并论文的全部来源误归给单个作者或 venue。
- 缓存 `get_or_fetch` 对同一路径 key 提供进程内 single-flight；Adapter 解析失败时只删除仍等于本次 payload 的缓存代际，避免旧请求覆盖或删除新结果。
- 关键词图支持复用已抽取关键词，默认每条边至少覆盖 2 篇论文，每篇最多使用 10 个词项，并在 `graph.graph` / `keyword_graph_stats` 中记录候选边、截断和实际规模。
- Markdown/CSV 导出新增作者、期刊、候选引用、引用覆盖原因和关键词图规模；多机构字段不会再被分号解析截断。

**验证命令与结果：**

```text
# 在 fc547da 的干净 detached worktree 中执行
cd code
python -m pytest
527 passed in 7.54s

python -m compileall src app.py
exit 0

git diff --check
exit 0
```

**Reviewer 记录：**

本批次按用户明确要求，只在最后开启过一次双子代理 Reviewer，两个 Reviewer 均未发现未处理 Critical 问题。

- Reviewer A 发现：self-citation 被误记为未匹配、Crossref 过滤/重复记录可掩盖空页、Crossref offset 顺序不稳定、同键缓存读取-抓取-写入存在并发覆盖、Semantic Scholar 未请求嵌套 `references.paperId`、合并作者亲和信息可能因代表来源猜测而丢失，以及 Citation 图方向文档矛盾。
- Reviewer B 独立确认：跨来源作者和 venue 会漏失/过度归属；Streamlit 主路径未展示候选/记录/唯一边/未匹配诊断；缺少 fetch→analysis→Pipeline→export 编排测试；原始候选引用数未传播；多机构 Markdown 被截断。
- 上述 Important/Minor 问题均在 `fc547da` 中按失败测试先行修复，并重新执行全量测试、编译和差异检查；未开启第二次 Reviewer。

**遗留项：**

- 本批次测试全部使用 fake session、临时缓存或本地 fixture，未访问真实外部 API；真实 Crossref 深分页、Semantic Scholar 限流和四源字段漂移仍需在最终验收阶段联网验证。
- Semantic Scholar 只使用前 1,000 条相关度窗口；若年份过滤或规范化去重消耗了窗口内记录，可能返回少于请求上限的结果，这是接口上限下的预期行为。
- Batch 14 的精确验证在干净 detached worktree 中完成；Batch 15 随后在主工作区接入 FastAPI/web 实现并执行全量验证。
- FastAPI 与后台任务由随后完成的 Batch 15 接入；React/Web 工作台、真实 API 规模实验和最终端到端视觉验收仍属于后续 Batch。


### Batch 15：FastAPI 后端、任务与离线演示

**状态：** DONE

**开始时间：** 2026-12-12

**完成时间：** 2026-12-12

**提交：**

- `a7b4f52`：新增 FastAPI 应用、后台任务管理器、持久化任务记录、结果/报告序列化、离线 demo、静态 fallback、中文输入校验和 20 个 Web API/任务测试；更新依赖与 README。
- Batch 15 状态收尾提交：写入最终验证、接口交接和遗留项。

**实现：**

- 新增 `web/app.py`，提供 `GET /api/health`、`POST /api/search`、`GET /api/jobs/{job_id}`、`POST /api/jobs/{job_id}/cancel`、`GET /api/jobs/{job_id}/result`、`POST /api/demo` 和 `GET /api/jobs/{job_id}/report?format=md|csv`。
- 搜索通过线程池后台执行，逐源记录 `queued/running/success/empty/failed/cancelled/timed_out`、论文数、耗时和错误；任务级状态区分 `completed/partial/failed/cancelled/timed_out`。
- 任务记录使用 UUID 和原子 JSON 写入 `data/jobs/`，完成结果写入独立 result 文件；服务重启后可读取历史任务和结果，启动时中断的活动任务会标记为失败。
- 任务有总超时预算，默认 30 秒，可由请求覆盖；底层默认 Adapter 使用剩余预算作为单次请求超时并关闭重试，任务定时器负责及时结束等待。取消只结束等待，迟到 runner 结果不会覆盖终态。
- 离线 demo 从 `tests/fixtures/sample_papers.json` 和 `sample_citations.json` 读取本地数据，走去重、作者/期刊对齐、关键词、趋势、关键词图、引用图、选题建议和 Markdown/CSV 导出，并返回 `is_demo=true`。
- `web/serializers.py` 输出 Paper、Citation、Author、Venue、Keyword、Trend、Graph 和 Suggestion 的 JSON；图统一转换为节点/边表，不使用 `json.dumps(nx.Graph)`，公开 Paper 不包含原始 API payload。
- 输入校验错误统一返回中文 `detail.errors` 字段定位；Semantic Scholar Key 支持请求参数或 `S2_API_KEY`，不进入任务文件、结果、报告或错误响应。
- `web/static/dist/` 已预留；存在 `index.html` 时非 `/api` 路由 fallback 到 React 入口，API 未知路径保持 JSON 404。

**验证命令与结果：**

```text
cd code
python -m pytest
546 passed in 8.50s

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**TDD 记录：**

先创建 `tests/test_web_jobs.py` 和 `tests/test_web_api.py`，在 `web`、FastAPI 尚未安装/实现时观察到收集阶段 `ModuleNotFoundError`；随后实现任务、序列化和 API，并逐步修复失败。输入校验中文字段错误另有单独失败测试先行覆盖。

**Batch 16 前端接口：**

- 创建检索：`POST /api/search`，请求体为 `topic/start_year/end_year/sources/limit_per_source/timeout_seconds/force_refresh`，返回 `202` 和 `job_id`。
- 轮询：`GET /api/jobs/{job_id}`，读取 `status/progress/current_stage/sources/errors/report_formats`。
- 结果：`GET /api/jobs/{job_id}/result`，直接消费 `summary/papers/citations/authors/venues/keywords/trend/graphs/suggestions/diagnostics`。
- demo：`POST /api/demo`；报告：`GET /api/jobs/{job_id}/report?format=md|csv`。
- 任务未完成、全失败、取消或超时时，结果/报告接口返回 `409` 中文错误；React 应先轮询任务终态再请求结果。

**遗留项：**

- 当前执行器是单进程线程池，多进程/多实例部署需要共享任务队列、租约和跨进程存储锁。
- 取消会立即停止 API 等待，但底层 HTTP 请求可能运行到自身超时；迟到结果被终态检查丢弃。
- React 页面、Recharts 图表、论文详情抽屉和视觉验收属于 Batch 16-18。
- 真实外部 API 的限流、字段漂移和长任务仍需要最终联网验收；本批测试全部使用 fake fetcher、临时目录和本地 fixture。


### Batch 16：React 工作台与设计系统

**状态：** DONE

**开始时间：** 2026-12-12

**完成时间：** 2026-12-12

**提交：**

- `993a81c`：新增 React + TypeScript + Vite + Tailwind CSS 工作台、字段级校验、任务轮询/取消、离线演示、最近查询、成功态概览、设计系统、启动脚本和前端构建契约测试。
- Batch 16 状态收尾提交：写入最终验证、视觉检查、WinError 10013 记录和 Batch 17 接口。

**实现：**

- 创建完整 `code/frontend/` 项目，使用当前稳定 React 19.3、Vite 8.4、Tailwind CSS 4.3、TypeScript 7 和 lucide-react 1.90；`package-lock.json` 固定依赖组合。
- 首屏直接呈现主题、年份、四源选择和每源上限，不包含营销页或独立 landing page。
- 前端实现字段级中文校验；提交后创建 FastAPI 任务并轮询整体进度、当前阶段和逐源状态，展示论文数、逐源耗时、错误、取消、失败和超时。
- 任务与结果状态使用骨架、`aria-live`、`progressbar`、`role="alert"`、焦点转移和状态文字；结果加载完成后焦点进入结果 H1。
- 最近查询保存到 `localStorage`，最多保留 6 条；同主题但配置不同的查询不会被误去重。
- 离线演示入口调用本地 fixture，不访问外部学术 API；演示结果明确标记 `is_demo`。
- 成功态提供摘要指标、来源健康、核心论文列表、证据说明和四个 Batch 17 分析视图占位。
- `src/types/api.ts`、`src/api/client.ts`、`src/hooks/useWorkspace.ts` 与 `features/` 分层，避免把 API、状态和页面逻辑塞进单个 `App.tsx`。
- Vite 构建输出固定到 `code/web/static/dist`，开发代理 `/api` 到 `127.0.0.1:8000`；构建产物忽略提交，只保留 `.gitkeep`。
- `code/start.ps1` 可在普通 PowerShell 中同时启动 FastAPI 与 Vite，复用已有健康后端，退出时清理自己启动的后端，并明确输出 WinError 10013 与非受限网络提示。
- `web/app.py` 的 API 版本更新为 `batch-16`；FastAPI 继续通过现有 SPA fallback 服务构建后的 React 入口。
- 新增 `DESIGN.md`，记录冷白/浅灰绿中性底、墨色文字、青绿主操作、琥珀增长、珊瑚风险、蓝色引用、8px 内圆角、响应式和可访问性规则。

**验证命令与结果：**

```text
cd code/frontend
npm install
exit 0（当前稳定依赖，0 vulnerabilities）

npm run typecheck
exit 0

npm run build
exit 0
dist/index.html
dist/assets/index-CGvTFQAi.css
dist/assets/index-DmT0HzK3.js

cd ..
python -m pytest
551 passed, 1 warning in 8.46s

python -m compileall src web app.py
exit 0

git diff --cached --check
exit 0
```

**浏览器与启动检查：**

- 1440×900、768×1024、390×844 均完成实际页面检查；移动端结果态 `scrollWidth == clientWidth`，未发现横向滚动、文字重叠或裁切。
- DOM 审计未发现重复 ID、未关联 label 的输入或无语义名称的交互控件；页面 H1/H2/H3 层级稳定。
- 字段校验实测会把焦点移动到“研究主题”，并显示字段级中文错误。
- 离线演示实测完成，7 篇去重论文、4 个来源、3 条引用图和 12.5% 重复率正常展示。
- 真实 Crossref 小样本在当前受限环境因 `WinError 10013` 失败；工作台正确显示失败、保留最近查询，并提示离线演示可用。没有把该联网失败伪报为成功。
- `start.ps1 -SkipInstall` 实测同时启动后端和 Vite；`8000/api/health` 与 `5173/api/health` 均返回 `batch-16`，Vite 代理有效；退出后两个端口均停止。

**TDD 记录：**

先创建 `tests/test_frontend_build.py`，在项目文件不存在时观察到 4 个失败、1 个跳过；实现项目后 5 个测试全部通过。

**Batch 17 接口：**

- `AnalysisViewId` 已覆盖 `overview/trends/keywords/citations/topics`。
- `AnalysisNavigation` 已提供 `onSelect` 与 `available` 扩展点；Batch 16 明确禁用并标注 Batch 17。
- `SearchResult` 已包含 `trend`、`keywords`、`graphs`、`suggestions`、`diagnostics` 等完整结果类型。
- `CorePaperList` 可继续扩展为完整论文视图和详情抽屉。
- Vite 输出与 FastAPI SPA fallback 契约稳定，Batch 17 引入 Recharts 不需要改变 API 路由。

**审查记录：**

按用户明确要求，本批未创建子代理或 Reviewer；全部完成后由总调度员统一审查。

**遗留项：**

- 当前环境禁止外部学术 API 套接字访问，真实在线检索仍需在非受限网络环境中复验。
- 最近查询只保存检索条件；刷新后自动恢复旧任务的交互留待后续。
- Batch 16 不展示趋势、关键词、引用或选题图表，不提供论文详情抽屉；这些属于 Batch 17。
- 前端构建产物不提交，FastAPI 服务生产 SPA 前必须执行 `npm run build`。


### Batch 17：Recharts 分析视图与导出

**状态：** DONE

**开始时间：** 2026-12-12

**完成时间：** 2026-12-12

**提交：**

- 本批次提交：新增 Recharts 结果视图、论文详情抽屉、Markdown/CSV 下载交互、报告元数据和 Batch 17 文档收尾。

**实现：**

- 安装 `recharts@3.11.3` 并接入来源健康横向条形图、年度趋势面积图和关键词频次/中心性散点图。图表视图动态加载，生产构建拆分为独立 chunk。
- 趋势图按查询年份生成完整横轴，缺失年份保持 `null` 与断线；趋势证据区区分新兴、上升、稳定和下降，并显示比较窗口与有限增长率口径。
- 来源健康图保留全部来源行，成功、空结果、失败和零结果同时通过颜色、文字、数值与逐源列表表达。
- 关键词视图提供频次/中心性散点、共现网络、分类筛选、节点上限、节点详情和响应式表格替代；引用视图提供记录数、唯一边数、未匹配数、匹配率、核心关系网络、节点详情、边表和未匹配原因。
- 选题视图展示频次、增长、中心性、引用支持四项线索强度组成、代表论文和趋势依据；用户文案统一使用“线索强度/启发式”，不使用统计概率表述。
- 后端 `TopicSuggestion` 新增 `score_components` 与 `score_weights`，序列化后供前端展示；原有 `confidence` 字段保持兼容。
- 论文视图使用响应式卡片和筛选，详情抽屉显示作者、期刊、年份、来源、摘要、DOI 外链和被引次数；支持焦点进入、Tab 循环、Escape 关闭和焦点恢复。
- Markdown/CSV 按钮通过统一 API 客户端下载，能够区分 409、网络错误和后端错误；部分结果仍允许导出。
- 报告新增生成时间、缓存状态、分析完整性、论文附录和部分分析说明；论文附录包含作者、期刊/年份、来源、DOI、被引数与摘要。
- 将 538 行 `SearchForm` 拆分为验证、字段原语、来源选择和主表单；新增 TSX 行数契约，当前所有 TSX 均不超过 380 行。
- `web/app.py` API 版本更新为 `batch-17`。

**验证命令与结果：**

```text
cd code/frontend
npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
553 passed, 1 warning in 8.62s

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**TDD 记录：**

先更新前端构建、报告、选题强度和 Web API 契约测试，观察到 7 个预期失败；随后完成 Recharts/视图/导出/报告实现并转为通过。完整测试从 Batch 16 的 551 项增加到 553 项。

**浏览器与导出检查：**

- FastAPI `8000` 与 Vite `5173` 实际启动，`/api/health` 返回 `batch-17`。
- 使用 Edge 完成离线演示，并实际检查概览、趋势、关键词、引用、选题、论文、关键词网络、论文筛选和论文详情抽屉。
- 论文详情抽屉已实际验证 Escape 关闭并把焦点恢复到触发论文。
- Markdown 按钮显示下载开始反馈；后端 Markdown/CSV 报告均返回 200，Markdown 含生成时间和论文附录，CSV 含论文附录。
- 截图保存在 `C:\Users\JJ\.codex\visualizations\2026\12\11\01a26397-6d47-7163-a085-5054820c07b1\batch17\`，包括桌面概览、趋势、关键词、关键词网络、引用、选题、论文和详情抽屉。
- 用户随后要求立即停止额外视觉探索，因此本轮未继续完成 390px 移动复验；该检查留待 Batch 18，不声称已通过。

**审查记录：**

按用户明确要求，本批未创建子代理或 Reviewer；由总调度员在 Batch 18 统一验收。

**Batch 18 待验收：**

- 在 1440px、768px 和 390px 实际复验六视图、网络、抽屉、导出、空态、失败态和键盘焦点。
- 验证部分来源失败、空结果、全失败和 409 报告场景的浏览器表现。
- 真实外部 API 小样本联调；当前环境仍可能受外部网络策略限制。
- 评估报告下载文件名、移动端详情抽屉安全区和长摘要可读性。
- 总调度员统一代码/数据审查和端到端视觉验收。


### Batch 18：全链路验收、视觉调试与交付

**状态：** DONE

**开始时间：** 2026-12-12

**完成时间：** 2026-12-12

**提交：**

- 本批次提交：完成结构化受限网络错误、任务模块拆分、响应式与可访问性修复、启动脚本、全量验证和交付文档。

**实现：**

- 新增 `network_restricted` 结构化错误。逐源进度返回 `error_code`，全失败任务错误返回同名错误码和中文恢复说明；前端不再显示底层 WinError 堆栈。
- 前端错误面板明确给出两条恢复路径：在普通 PowerShell 中运行 `code\start.ps1`，或使用离线 demo 完成功能验收。
- 将 1,071 行 `web/jobs.py` 拆分为 `job_models.py`、`job_store.py`、`job_runner.py` 和生命周期编排层；`web.jobs` 继续兼容 `JobManager`、`PipelineRunner`、`JobRecord`、`SourceProgressState` 和 `JobStore` 导入。
- 抽取统一的任务上下文执行流程，在线与 demo 任务共享定时器、取消、超时、失败和收尾逻辑，移除重复状态处理。
- 主要按钮、筛选控件和导航目标提升到至少 40px；移动导航保持 44px。
- 关键词和引用表格在 1024px 以下切换为逐条列表，避免平板内部横向滚动。
- 移动端网络图提高标签字号、隐藏次要标签并增强边线对比度；节点增加 `aria-pressed`。
- 论文抽屉增加安全区、背景根节点 `inert`、Tab 循环、Escape 关闭和焦点恢复；移除在后台标签页可能停留于透明首帧的抽屉动画。
- 新增 `start-backend.ps1`。`start.ps1` 增加健康就绪轮询、独立后端启动、`-Build` 生产构建入口和结构化网络提示。
- API 和前端包版本更新为 `batch-18` / `0.18.0`。

**验证命令与结果：**

```text
cd code/frontend
npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
555 passed, 1 warning in 8.56s

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**TDD 记录：**

先新增受限网络失败测试，观察到任务错误码仍为 `job_failed`；随后实现 `network_restricted`、逐源 `error_code` 和用户安全消息，并补充 Web API 契约测试。完整测试从 Batch 17 的 553 项增加到 555 项。

**启动与 health：**

- `start.ps1 -SkipInstall` 实际启动 FastAPI 与 Vite；
- `/api/health` 和 Vite `/api` 代理均返回健康状态；
- `start-backend.ps1` 提供独立后端启动和 `-Reload`；
- 脚本语法通过 PowerShell Parser 检查。

**浏览器与视觉检查：**

- 截图目录：`C:\Users\JJ\.codex\visualizations\2026\12\11\01a26397-6d47-7163-a085-5054820c07b1\batch18\`。
- 1440×900：检索页、概览、趋势、关键词、引用、选题和论文截图已保存。
- 390×844：检索页、概览、趋势、关键词、引用、选题、论文和受限网络错误态截图已保存。
- 768×1024：检索页和概览截图已保存。
- 已检查视口 `scrollWidth == clientWidth`，未发现页面级横向滚动或文字重叠。
- 真实 Crossref 小样本仍返回 WinError 10013；后端结构化识别，离线 demo 完成全链路验证。
- 用户随后要求停止额外视觉探索，因此未补齐 768px 六类分析视图的逐页截图；最终审查应补齐。
- Edge 扩展截图未能可靠合成 React portal 抽屉，但 DOM 命中层、焦点、`inert`、边界和关闭恢复已实际验证。

**审查记录：**

按用户明确要求，本批未创建 Reviewer 或子代理。Batch 18 只完成开发与基础验收；最终代码/数据审查和端到端视觉验收仍待总调度员统一启动。

**遗留项：**

- 当前环境仍禁止外部学术 API，真实在线检索需在非受限网络复验。
- 768px 分析视图截图不完整。
- 任务执行器仍为单进程线程池。
- 大规模真实语料实验尚未执行。

### Final Repair：最终统一修复

**状态：** DONE

**完成时间：** 2026-12-12

**范围：** 只处理最终代码/数据审查提出的 Critical、Important 和低风险 Minor 项，不做无关重构。

**修复：**

- 引用 UI 统一为 `citing_paper_id -> cited_paper_id`，表头、说明、移动端文案和契约测试一致；
- `web.app` 导入不再恢复任务；恢复、孤儿结果清理和保留策略移动到 ASGI lifespan / 显式 `JobManager.start()`；
- Pipeline `diagnostics.errors` 使任务进入 `partial`，前端显示分析组件异常；
- 增加崩溃窗口测试：活动任务留下 result 时，启动恢复后标记失败并清理孤儿结果；
- 活跃 jobId 写入 localStorage，刷新恢复；最近查询可恢复任务；新检索前先取消旧任务；
- 结果 JSON 只保留 canonical `graphs`，论文/关键词默认限量为 500/200，并返回 `limits`、`totals`；
- 搜索表单增加强制刷新、总超时和引用元数据成本开关，runner 向 Semantic Scholar 显式传 `include_references`；
- health 校验 `service=wenmai-api`；10013 提示区分本地端口绑定与外部 API 网络失败；开发模式退出默认保留后端；
- 使用 `npm ci`，补充 PowerShell health 行为测试、Trends 可访问表、Tab ARIA、40px 触控目标、自环、sticky 偏移、统一视图注册表和 Vite 文档代理；
- venue 平均引用只按已知引用数计算；`Author.aliases` 未做跨来源归并，保留为已知限制。

**TDD 记录：**

先新增 `tests/test_final_repair.py`、`tests/test_start_scripts.py` 和 `frontend/tests/ui-contracts.test.mjs`，观察到导入副作用、lifespan 未恢复、组件错误仍 completed、孤儿结果、重复图字段、引用参数缺失、venue 平均口径、health 服务校验及 9 个前端契约失败；逐项实现后全部转绿。

**验证：**

```text
cd code/frontend
npm ci
npm test
9 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
567 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

离线 smoke：`/api/health` 返回 `ok/wenmai-api`，`/` 返回 200，demo 任务 completed，7 篇去重论文，canonical graphs 存在且无顶层重复图字段。

**遗留项：**

- 真实外部学术 API 仍需在非受限网络复验；
- 单进程线程池仍不支持多实例共享队列；
- `Author.aliases` 跨来源归并未在本轮低风险范围内实施；
- 768px 六类分析视图截图仍未补齐，不影响本轮代码/数据修复验收。

### Batch 19：数据质量、作者补全与来源可靠性

**状态：** DONE

**完成时间：** 2026-12-12

**提交：**

- 本批次提交：新增默认论文质量门、质量报告、多来源作者补全、来源真实耗时/可重试状态、Semantic Scholar 429 单次重试、capabilities 接口和前端来源健康展示。

**实现：**

- 新增 `src/processing/quality.py`：`PaperQualityEvaluator` 过滤封面、目录、编委会、前页、索引、ISBN 页和出版社说明；仅在标题、来源/期刊/出版社关系、作者、摘要/关键词和引用数同时满足条件时过滤 `IEEE Computer Society` 前页。
- 正常但缺作者的研究论文保留，并通过 `authors_available=false`、`metadata_completeness` 与 `quality_flags` 标注。
- 去重前和去重后均从所有 `source_records` 的真实 author 字段补全作者；出版社、期刊和来源名不会进入作者列表。
- `SourceFetchResult`、`MultiSourceFetchResult`、`PipelineResult`、任务状态和结果 API 增加质量报告、抓取/保留/过滤数、原因、`elapsed_ms` 和 `retryable`。
- 所有来源耗时使用 `perf_counter` 测量；失败来源同样保留真实耗时。
- Semantic Scholar 默认仅自动重试一次；429 优先使用 `Retry-After`，否则使用带抖动的指数退避，最终 429 标记 `retryable=true`。Web runner 显式保留这一次重试预算。
- 新增 `GET /api/capabilities`，只返回 `semantic_scholar_key_configured`、`recommended_limit` 和 `anonymous_rate_limit_notice`，环境 Key 不出现在响应中。
- 前端来源健康显示保留/过滤数量、毫秒耗时和可重试状态；未配置 Key 时在侧栏显示克制提示。
- `include_low_quality` 已贯穿搜索请求、任务记录、runner 和 Pipeline，默认关闭，暂不增加界面开关，留给 Batch 22。
- 旧结果通过 `normalize_result_payload` 补齐质量字段和默认报告，保持 API/前端兼容。

**TDD 记录：**

先新增 `tests/test_batch19_quality.py`，观察到 8 个预期失败：60 条样本未过滤、缺少 `include_low_quality`、作者未从 source records 回填、来源无计时/可重试字段、S2 默认重试 3 次、缺少抖动、capabilities 404、API 来源契约缺字段。实现后补测公开旧结果无 `raw` 的 19 条 IEEE 前页、Web runner S2 重试预算、旧结果兼容；逐项转绿。

**真实样本回归：**

使用当前 `computer` 的 60 条公开结果重新运行质量门：过滤 20 条（19 条 `IEEE Computer Society` 前页 + 1 条 ISBN 页），保留 40 条；`Computers and Artificial Intelligence` 作为真实缺作者论文保留并标记 metadata incomplete。

**验证：**

```text
cd code/frontend
npm test
9 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
578 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

浏览器烟测：FastAPI 生产构建在 `http://127.0.0.1:8000` 启动；桌面和 390×844 移动端离线演示均显示逐源“保留/过滤/耗时”、来源图表和匿名 Key 提示；移动端 `scrollWidth == clientWidth`，无页面级横向溢出。

**审查记录：**

按用户明确要求，本批未创建 Reviewer 或子代理。

**Batch 20 交接：**

- 来源健康已提供 `retained_count`、`filtered_count`、`filter_reasons`、`elapsed_ms` 和 `retryable`，可直接作为来源图表升级的数据契约；
- `Paper.quality_flags` / `metadata_completeness` 可供 Batch 21 的论文完整度筛选与详情展示使用；
- Batch 22 已有后端 `include_low_quality` 参数和旧任务默认值，无需修改质量门本身。

### Batch 20：图表与交互网络图升级

**状态：** DONE

**完成时间：** 2026-12-12

**提交：**

- 本批次提交：升级确定性 `d3-force` 关键词/引用网络、高权重边筛选、邻域高亮、引用诊断中文解释和 Recharts 视觉语言，并完成桌面/移动端实际截图验收。

**实现：**

- 安装 `d3-force@3.0.1` 与 `@types/d3-force@3.0.10`，前端包版本更新为 `0.20.0`，API 版本更新为 `batch-20`。
- 新增 `charts/network/networkLayout.ts`：固定 seed、固定初始位置、关键词 170 tick / 引用 190 tick，结束后停止 simulation；节点大小按 degree、degree centrality、PageRank 或 incident citation count 映射。
- 新增 `networkSelection.ts`：所有边先按权重降序、端点稳定排序，再截断；关键词最多 24 条边，引用最多 36 条边。邻接辅助函数同时覆盖入边与出边。
- 新增 `NetworkNodes.tsx`、`NetworkEdges.tsx`、`NetworkLegend.tsx`：节点、边、图例拆分；引用边为有向曲线，箭头停在目标节点外缘，自环保留独立路径。
- 关键词网络默认最多 16 个节点；新兴、上升、稳定、下降、数据不足分别使用蓝、琥珀、青绿、珊瑚、中性灰。关键词散点按同一分类分组着色。
- hover、键盘焦点和选择状态共享一跳邻域高亮；非邻域节点与边降低对比度。标签在四周候选位置中避让，超长文本截断并保留完整可访问名称。
- 移动端网络使用 420×500 专用布局视口，提高标签有效字号并隐藏次要标签；`prefers-reduced-motion` 关闭网络过渡，Recharts 全部关闭动画。
- 趋势图增加渐变、虚线网格、轴线、最新观测标记和统一 Tooltip，缺失年份继续使用 `null` 断线；来源健康图用状态色表达保留数，并用琥珀色单独表达过滤数。
- 引用空态显示中文原因和恢复建议；`reference_not_in_result_set`、`reference_identifier_missing`、`ambiguous_reference` 均翻译为标题、解释、建议和技术代码。
- `KeywordsView` 拆出 `KeywordNodeDetail`、`KeywordTable`；`CitationsView` 拆出 `CitationMetrics`、`CitationNodeDetail`、`CitationTable`、`CitationDiagnostics`。全部 TSX 低于 350 行，当前最大为 333 行。

**TDD 记录：**

先在 `frontend/tests/ui-contracts.test.mjs` 新增 6 项契约测试，观察到 5 个预期失败：布局模块缺失、边筛选模块缺失、邻接辅助模块缺失、中文诊断模块缺失、移动标签布局模块缺失。实现后全部转绿，并补空引用视图中文恢复建议测试；前端从 9 项增加到 15 项。

**验证：**

```text
cd code/frontend
npm test
15 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
578 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

**浏览器与视觉检查：**

- FastAPI 生产构建在 `http://127.0.0.1:8010` 启动，`/api/health` 返回 `batch-20`，离线 demo 恢复 7 篇去重论文。
- 1440×900 检查关键词散点、关键词网络、引用有向网络和来源健康图；引用箭头位于目标节点外缘，节点角色色和边权重层级清晰。
- 390×844 检查关键词与引用网络；移动端可见标签分别为 8 条和 6 条，DOM 包围盒重叠数均为 0；`documentElement.scrollWidth == clientWidth`，无页面级横向溢出。
- 引用移动端 3 条关系边均存在 `marker-end`，箭头没有被节点覆盖；自环保留由组件契约测试覆盖。
- 截图保存在 `C:\Users\JJ\.codex\visualizations\2026\12\11\01a26397-6d47-7163-a085-5054820c07b1\batch20\`：`keywords-1440.png`、`citations-1440.png`、`keywords-390.png`、`citations-390.png`。

**审查记录：**

按用户明确要求，本批未创建 Reviewer 或子代理，也未执行 `git push`。

**Batch 21 交接：**

- `Paper` 已包含 `authors_available`、`metadata_completeness` 和 `quality_flags`，可直接用于作者、摘要、DOI、期刊、年份完整度筛选与排序。
- 当前 `src/lib/paper.ts` 的 `formatAuthors` 仍返回“作者信息待补充”占位；Batch 21 应拆为可空格式化函数，列表缺作者时省略该行，详情只提示一次。
- 论文列表、详情抽屉、作者/期刊模型和核心论文排序均已存在；作者与期刊排行只应聚合当前结果中已返回的 `authors` / `venues`，不得虚构。
- 图表 token 与网络分类色已集中在 `src/charts/chartTokens.ts`，论文完整度状态应沿用现有 success/empty/failure 语义色，不另造单色体系。

### Batch 21：论文、作者与元数据呈现

**状态：** DONE

**完成时间：** 2026-12-12

**提交：**

- 本批次提交：去除重复作者占位，增加五项元数据完整度、论文筛选排序、当前结果作者/期刊排行和 Batch 21 文档收尾。

**实现：**

- `formatAuthors` 改为 `string | null`，空数组和纯空白作者返回 `null`；新增 `paperCitationContext`，列表只在作者、期刊或年份存在时渲染上下文行。
- 核心论文、论文清单和选题代表论文均省略空作者行；论文详情只在作者字段显示一次“作者字段未收录”。
- 新增五项完整度派生：作者、摘要、DOI、期刊/会议、年份。派生逻辑使用 `metadata_completeness`，同时复核当前字段，避免后端布尔值与实际空值冲突。
- 论文卡片显示“元数据完整”或“元数据部分缺失 N”，核心论文和完整清单使用同一紧凑徽标。
- `filterAndSortPapers` 支持搜索、年份、来源、最低被引、完整度和稳定排序；题名与 `paper_id` 作为并列排序键。
- 论文清单新增五个 40px 控件：筛选年份、筛选来源、最低被引、筛选元数据、排序方式；390px 下单列布局。
- `buildAuthorRankings` 与 `buildVenueRankings` 只读取当前结果的 `authors` / `venues`，空名称、空 paper ID、以及不在当前返回论文集合中的实体全部排除。
- 作者与期刊排行默认显示前 5 项；点击后显示当前范围并收敛论文清单，可通过“清除范围”或“重置筛选”恢复。
- 详情拆为 `PaperDetailContent.tsx` 与 `PaperMetadataCompleteness.tsx`，保留 DOI 外链、来源、被引、摘要和关键词；焦点陷阱与抽屉行为不变。
- 前端包版本更新为 `0.21.0`，API 版本更新为 `batch-21`。

**TDD 记录：**

先在 `frontend/tests/ui-contracts.test.mjs` 新增 7 项 Batch 21 契约，观察到 7 个预期失败：空作者返回占位、列表显示占位、排行辅助函数缺失、筛选排序辅助函数缺失、筛选/排行 UI 缺失、详情完整度组件缺失、代表论文显示占位。实现后前端从 15 项增加到 22 项并全部通过。修正一处测试夹具：空作者搜索词从只命中部分论文的 `older partial` 改为三篇均命中的 `paper`。

**验证：**

```text
cd code/frontend
npm test
22 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
578 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

**浏览器与视觉检查：**

- FastAPI 生产构建在 `http://127.0.0.1:8021` 启动，`/api/health` 返回 `batch-21`，离线 demo 加载 7 篇去重论文。
- 1440×900：论文视图无横向溢出；5 个筛选控件高度均为 40px；作者/期刊排行各 5 项；来源筛选实测从 7 篇收敛到 1 篇；作者排行实测收敛到 Alice Chen 对应 1 篇；详情显示 5/5 元数据完整度。
- 390×844：`documentElement.scrollWidth == documentElement.clientWidth == 390`；筛选控件与 10 个排行入口高度均为 40px；排行和论文卡片单列可读。
- demo 页面中“作者信息待补充”出现次数为 0；7 张论文卡片均无空作者行，含 DOI/期刊缺失的条目显示“元数据部分缺失 2”。
- 截图保存在 `C:\Users\JJ\.codex\visualizations\2026\12\11\01a26397-6d47-7163-a085-5054820c07b1\batch21\`：`papers-1440.png`、`papers-390.png`、`papers-390-viewport.png`、`papers-390-list.png`、`papers-390-cards.png`。

**审查记录：**

按用户明确要求，本批未创建 Reviewer 或子代理，也未执行 `git push`。

**Batch 22 交接：**

- `filterAndSortPapers` 和 `PaperFilterState` 已提供前端纯函数筛选入口，可在分享链接恢复或低质量记录开关后复用。
- `PaperDetailContent` 可从抽屉独立渲染，后续增加代表论文或趋势证据上下文时不需要改焦点与 portal 逻辑。
- `buildAuthorRankings` / `buildVenueRankings` 严格使用后端返回实体并只统计当前已返回论文，Batch 22 不应从前端字符串重新构造作者或期刊。
- 当前 API 结果契约未新增字段，仍使用 Batch 19 的 `authors_available`、`metadata_completeness`、`quality_flags`；`batch-21` 只标记界面版本。
- Batch 22 的 `retry-failed`、分享链接、最近查询恢复、图表 CSV 和 `include_low_quality` 界面开关均尚未实现。

### Batch 22：失败重试与实用功能拓展

**状态：** DONE

**完成时间：** 2026-12-12

**提交：**

- `95a320f`：Batch 22 WIP 检查点，包含任务模型、失败来源重试、分享链接、URL/localStorage 恢复、图表 CSV 和低质量记录开关的主体实现。
- `8407053`：完成收尾修复，手工重试覆盖任意失败来源、分享链接保持当前分析视图、低质量记录 Web 任务级测试和 409 接口契约测试。
- 文档收尾提交：更新本状态文档和 Batch 23 交接检查点。

**实现：**

- `JobRecord`、持久化存储和 `JobExecutionContext` 增加 `include_low_quality`、`parent_job_id` 与 `retry_sources`；旧任务记录缺字段时保持向后兼容。
- `POST /api/jobs/{job_id}/retry-failed` 返回 202 和子任务，只请求父任务中 `status=failed` 的来源，不重新请求成功来源。手工重试不再依赖自动重试标记 `retryable`，以便网络恢复或上游临时异常后主动恢复。
- 父任务未终态返回 409 `parent_not_terminal`；父任务没有失败来源返回 409 `retry_unavailable`。测试通过 API 覆盖两种状态，并验证父任务运行期间不会被重试。
- 父任务成功来源的完整内部结果写入 `retry-snapshot.json`；子任务合并成功论文、引用和来源状态后重跑去重、质量门、趋势、关键词、引用图和选题分析。已成功结果不会因失败来源重试而丢失。
- 分享 URL 使用 `job` 和 `view` 查询参数；URL job 优先于浏览器 localStorage，最近查询可恢复任务。刷新后当前 `job/view` 与选中分析视图保持，不再被结果加载逻辑重置到概览。
- 趋势、来源、关键词、引用和选题视图提供基于当前可见数据的 CSV 下载；引用 CSV 使用当前网络图节点上限下的同一边集合，并已在浏览器下载核对三条关系与页面一致。
- 高级设置增加“包含低质量记录”，前端默认值和后端 `SearchRequest.include_low_quality` 默认均为 `False`。Web 任务级测试验证默认过滤 IEEE 前页，显式开启后保留该记录并标记 `low_quality_included`。

**TDD 记录：**

Batch 22 WIP 初始聚焦测试为后端 4 项、前端 28 项。收尾时先新增失败测试并实际观察到 3 个失败：非 `retryable` 的手工失败来源无法重试、分享链接加载结果后视图被重置为概览、非 `retryable` 部分失败不显示重试按钮。修复后增加 Web 任务级低质量开关测试和父任务运行中 409 API 测试；最终后端 Batch 22 为 6 项、前端契约为 29 项并全部通过。

**验证：**

```text
cd code/frontend
npm test
29 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
584 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

**浏览器验收：**

- FastAPI 使用最新 Vite 构建在 `http://127.0.0.1:8032` 启动，`/api/health` 返回 `batch-22`，离线 demo 加载 7 篇去重论文。
- 切换到引用视图后 URL 为 `?job=<job_id>&view=citations`；刷新后仍保持引用视图和 `job/view` 参数。
- 使用该分享 URL 在独立新标签页打开，恢复同一任务的引用视图、3 条引用记录和 100% 当前结果集匹配率。
- 下载引用 CSV 后核对内容，三条 `citing_paper_id -> cited_paper_id` 与页面引用关系表一致。
- 本次外部学术 API 仍受运行环境网络限制，重试、失败恢复和低质量开关使用注入假 fetcher/本地 demo 验证，未声称完成真实网络联调。

**审查记录：**

按用户明确要求，本批未创建 Reviewer 或子代理，也未执行 `git push`。

**遗留项：**

- 真实 Crossref、OpenAlex、Semantic Scholar 和 arXiv 网络重试需在非受限网络复验；当前自动化证据为假 fetcher、本地 fixture 和离线 demo。
- 请求体中的 `semantic_scholar_api_key` 按既有安全约束不落盘；服务重启后的手工重试需继续通过 `S2_API_KEY` 环境变量提供 Key。
- 任务执行器仍是单进程线程池，不支持多实例共享队列。

**Batch 23 交接：**

- Batch 22 的 `POST /api/jobs/{job_id}/retry-failed`、409 语义、重试快照合并和低质量开关已由后端测试覆盖；Batch 23 应通过本地假 fetcher 服务完成部分失败、手工重试和结果保留的浏览器级验收。
- `resolveInitialJobId`、`analysisViewFromUrl`、`workspaceUrl` 和 `syncWorkspaceUrl` 已形成 URL 恢复入口；Batch 23 应覆盖 1440、768、390 三种视口的刷新和分享恢复。
- 趋势、来源、关键词、引用、选题 CSV 生成集中在 `frontend/src/lib/csv.ts`；Batch 23 应复核下载文件编码、文件名和当前筛选是否一致。
- Batch 19-21 的质量门、作者/完整度筛选和网络图交互已包含在 584 项后端测试与 29 项前端契约中，最终统一审查仍需执行完整浏览器回归。
- Batch 23 完成后才执行一次 `git push`；最终双智能体审查继续按总计划执行。

### Batch 23：集成、全页面自适应验收、代码清理与冗余模块审计

**状态：** DONE

**完成时间：** 2026-12-12

**提交：**

- `007c9fa`：完成 Batch 23 实现、代码拆分、结构化失败来源契约、假 fetcher 浏览器验收脚本、前端 32 项契约和文档待收尾状态更新。
- 文档收尾提交：更新 `CODE_AUDIT.md`、README、DESIGN、PROJECT_STATUS、FINAL_ACCEPTANCE、BATCH_STATUS 和 RESUME_CHECKPOINT。

**实现：**

- 新增 `frontend/scripts/batch23-acceptance.mjs` 与 `scripts/batch23_acceptance_server.py`，使用本地 Edge + `playwright-core` 和确定性假 fetcher 完成可重复的浏览器/API 验收。
- 覆盖部分来源失败、`retry-failed` 只请求失败来源、父任务成功结果合并、409 `retry_unavailable`、409 `parent_not_terminal`、分享链接恢复、引用 CSV、报告 CSV 和低质量记录开关。
- 1440×900、768×1024、390×844 对检索、六类分析视图、详情抽屉、部分失败和高级设置执行全页滚动 DOM 检查；检查横向溢出、可见控件重叠、文字裁切、40px 触控目标。
- 键盘验证 Tab ARIA 的 ArrowRight/Home，以及详情抽屉的焦点进入、背景 `inert`、Escape 关闭和焦点恢复。
- 失败来源错误码加入 `SourceFetchResult`、重试快照、结果 JSON 和前端 `ResultSource`，任务进度与结果 API 统一保留 `error_code`。
- 新增 `analysisViewIds.ts` 统一六类视图 ID；`jobState.ts` 统一状态判断；`workspaceErrors.ts` 收拢恢复错误映射。
- 原 `lib/paper.ts` 拆为 `paperMetadata.ts` 与 `paperCollection.ts`，删除无引用兼容聚合层。
- 原 515 行 `networkLayout.ts` 拆为 `networkGeometry.ts`、`networkLabelLayout.ts` 和约 170 行 d3 编排模块。
- 删除未引用的 `formatDateTime()`、`KEYWORD_CATEGORY_LABELS`、公开 `reportUrl` 导出、`SearchRequest.public_payload()`、`ResponseCache.delete()` 和未使用质量报告别名属性。
- 保留 `app.py`、`src/visualization/charts.py`、`src/visualization/app_helpers.py` 作为 legacy 生产路径，不在本批整体删除。
- API 版本更新为 `batch-23`，前端包版本更新为 `0.23.0`。

**TDD 记录：**

- 先新增 `tests/test_batch23_contracts.py`，观察到结果 JSON 失败来源缺少 `error_code` 后实现并转绿。
- 先新增前端 3 项契约，观察到 `analysisViewIds.ts`、`jobState.ts`、`workspaceErrors.ts` 缺失后拆分实现并转绿。
- 先更新 health 契约到 `batch-23` 并观察失败，再更新 API 版本与服务健康契约。

**验证：**

```text
cd code/frontend
npm test
32 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
585 passed, 1 warning

python -m compileall src web app.py
exit 0

python -m pyflakes src web app.py
exit 0

python -m vulture src web app.py --min-confidence 80
no findings

cd ..
git diff --check
exit 0
```

**浏览器与 API 验收：**

- 假 fetcher 服务在 `http://127.0.0.1:8043` 启动，FastAPI health 使用 `batch-23` 构建。
- 自动化报告共 42 项检查，32 项三视口 DOM 扫描，35 次截图断言落到 33 个唯一 PNG 文件，全部非空。
- 三视口均未发现页面级横向溢出、当前视口触控目标不足、文字裁切或可见交互控件重叠。
- 分享链接在独立新页面恢复同一任务和引用视图；CSV 表头与下载文件核对通过。
- 本轮成功性证据全部来自假 fetcher、本地 fixture 和浏览器自动化；真实外部 API 网络限制未伪报为成功。

**代码审计：**

- 审计结论和分类见 `doc/archive/audit/CODE_AUDIT.md`。
- `python -m vulture --min-confidence 80` 与 pyflakes 无生产问题；`ts-prune` 无未引用生产文件。
- Python 400 行以上模块主要为算法、legacy 图表或同一事务边界编排，本批不做无关大重构。

**审查记录：**

按用户明确要求，本批未创建 Reviewer 或子代理，也未执行 `git push`。

**最终审查入口：**

- 代码与数据审查：从 `doc/archive/audit/CODE_AUDIT.md`、`src/apis/aggregator.py`、`web/serializers.py`、`web/job_runner.py` 和三视口验收报告开始。
- 端到端与视觉审查：运行 `python scripts\batch23_acceptance_server.py --port 8043`，再在 `frontend` 运行 `npm run acceptance:browser`；截图目录为 `C:\Users\JJ\.codex\visualizations\2026\12\12\01a2691f-4e61-7881-aafc-2484fd0be035\batch23\`。
- 真实联网限制仍需在非受限网络复验，不与假 fetcher 验收混淆。

### Batch 24：最终审查问题修复与重新验收

**状态：** DONE

**完成时间：** 2026-12-12

**基线：** `d1c2ba2`

**实现：**

- 作者疑似链接改为规范姓名/token/姓氏/首字母候选桶，2,000 与 5,000 作者分别约 0.022 秒与 0.059 秒；Pipeline 与候选比较支持协作式 deadline/cancel。
- 质量门只在题名标记且缺作者、摘要、关键词、引用等证据时过滤；补齐 Copyright、Front Cover 和 Untitled 变体；占位题名保留独立标记。
- 任务、结果、概览、Markdown/CSV 报告统一使用 `fetched_count`、`quality_retained_count`、`deduplicated_count`；来源 API 删除同名异义的 `paper_count`。
- 公开结果对 citations、authors、venues、keywords、graphs 和代表论文执行已返回论文交集约束，并增加独立上限/完整 totals。
- 疑似同名作者在排行中按连接组聚合为“身份待核验”，显示机构并合并论文范围。
- 四源 Adapter 共用绝对截止时间；分页、重试、退避和请求前均检查 deadline/取消，超时后不再发起新页或新请求。
- 前端将轮询、结果加载、分享恢复、下载失败拆成独立 retry；非轮询错误不再通过“新建检索”清空当前 workspace。
- 前后端 CSV 对 `= + - @` 起始单元格加安全前缀。
- retry 快照缺失返回 409 `retry_snapshot_unavailable`，不再静默使用公开 500 篇结果。
- 390px SVG 网络节点增加透明命中圆；验收脚本扫描 `role="button"`，实测最小 52.62×48.57px。
- 开启低质量记录后，论文列表与详情显示 `quality_flags` 中文标签。

**TDD 记录：**

- 新增 `tests/test_batch24_contracts.py`，先观察到质量门、统计字段、501 篇边界、快照缺失、CSV、deadline 和作者性能共 23 项失败，再实现转绿。
- 前端新增 7 项失败契约，覆盖 CSV 公式、作者身份组、quality flags、SVG 命中区、retry action、URL 保留和统计口径，最终 39 项全部通过。

**验证：**

```text
cd code
python -m pytest
609 passed, 1 warning

python -m compileall src web app.py
exit 0

python -m pyflakes src web tests/test_batch24_contracts.py
exit 0

python -m vulture src web app.py --min-confidence 80
no findings

cd frontend
npm test
39 passed

npm run typecheck
exit 0

npm run build
exit 0
```

**浏览器验收：**

- FastAPI 最新构建 `http://127.0.0.1:8043` 与 Vite `http://127.0.0.1:5173` 各执行同一套矩阵。
- 每个入口 46 项检查、40 次截图断言（38 个唯一 PNG）、32 项三视口 DOM 扫描；最小 PNG 42,277 bytes。
- 覆盖 demo、部分失败、失败来源合并、分享恢复、轮询/结果/恢复/下载 retry、CSV 和低质量 flags。
- 390px 网络 `role="button"` 节点最小 52.62×48.57px，无横向溢出、裁切或控件重叠。
- 截图：
  `C:\Users\JJ\.codex\visualizations\2026\12\12\01a2695e-9565-79b3-ad0e-d2bb27458dcc\batch24\`
  `C:\Users\JJ\.codex\visualizations\2026\12\12\01a2695e-9565-79b3-ad0e-d2bb27458dcc\batch24-vite\`

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 32：最终审查遗留修复与冗余审计

**状态：** DONE

**完成时间：** 2026-12-13

**基线：** `6a0dd8e`

**实现：**

- 持久化结果恢复保留完整 `limits`，作者 500、期刊 200、关键词 200、引用 1000、关键词图和引用图按既有节点/边窗口重新截断；新增 501/201/1001 超限持久化恢复测试。
- 失败来源重试后的头部完成来源数改用合并 `result.sources`；父任务 Crossref 成功、重试 OpenAlex 仍失败时显示 1 个来源已完成。
- direction 只对匹配 job 生效；job 变化或无 job 时清理 direction，旧任务同名方向不会在新任务恢复。
- 方向卡片根节点写入稳定锚点，hash/hashchange 命中自动展开 details；待办“打开原分析”和“查看论文范围”先关闭抽屉，避免背景保持 inert。
- `ensure-dist-gitkeep.mjs` 从 Git HEAD 恢复 `.gitkeep` 的精确字节；真实执行 `npm run build` 后占位文件不再变脏。
- 引用表候选边总数改用结果引用图真实边数，“另有候选边”提示恢复可达。
- result 存在但 `sources` 为空时回退任务来源，兼容旧结果和历史退役来源。
- 版本更新为 `batch-32` / `0.32.0`；活动来源仍严格为 Crossref、OpenAlex、arXiv。

**TDD 记录：**

- 新增 `tests/test_batch32_contracts.py`，首轮 2 项失败：作者集合恢复为 501、构建占位脚本写入错误字节。
- 前端新增 5 项失败：合并头部仍显示 0 个来源完成、direction 未按 job 隔离、方向卡片缺根锚点、引用候选差值恒为 0、空 `sources` 未回退。
- 浏览器首轮发现“打开原分析”同文档 hash 导航时待办抽屉仍使 `#root` inert；实现导航前关闭抽屉后重跑通过。

**正式 8000 Web 验收：**

- `/api/health`：`ok / wenmai-api / batch-32 / production`；Uvicorn PID `40916`；
- 5173、8043 均未监听；
- demo 任务 `e4e73579821b4d9bbc723fe98ca1446f`：六档视口 × 六视图 36 项通过，7 张截图，控制台错误 0；
- 验证 hash 根锚点 `direction-emerging-observability-secure` 自动展开；“新建检索”后 URL 清理为 `http://127.0.0.1:8000/`，job/view/direction 全部删除；
- 真实三源任务 `31d22e832be6446b850123879f72b7fe`：`software testing`，2021–2026，每源 20 条，任务 `completed`；

| 来源 | 状态 | 抓取 | 耗时 |
|---|---|---:|---:|
| Crossref | success | 20 | 2.531 ms |
| OpenAlex | success | 20 | 10.291 ms |
| arXiv | success | 20 | 2.577 ms |

- 60 条去重为 48 篇；论文初始 20/48，页大小 50 可切换；关键词 30/200；核心论文 6/48；
- 方向 6 个，覆盖 `emerging`、`bridging`、`foundational`；相关论文 30 条；
- 方向加入待办、论文范围跳转、相关度排序、390px 待办/方向页均通过，`scrollWidth=390`。

**证据：**

```text
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32\
C:\Users\JJ\.codex\visualizations\2026\12\13\01a26b59-f0d6-74d2-9dca-4bae0286187a\batch32-live\
```

**验证：**

```text
python -m pytest
577 passed, 1 warning

npm test
69 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

pyflakes / vulture / git diff --check
通过
```

**审查记录：**

本批只执行一轮统一最终核查；未执行 `git push`。

### Batch 31：结果分页、方向待办与关键词相关论文

**状态：** DONE

**完成时间：** 2026-12-13

**基线：** `88e2daf`

**实现：**

- 新增共享 `lib/pagination.ts`、`hooks/useVisibleItems.ts` 和 `components/ui/PaginationFooter.tsx`；论文默认 20 条并支持 20/50/100，关键词 30 条，引用边 12 条，核心论文 6 条。
- 所有受控列表显示“当前显示 X / 共 Y”，提供加载更多/查看更多；论文加载步长随每页选择变化，其余保持固定步长。
- 新增 `lib/directionTodos.ts` 与 `useDirectionTodos`，以 `jobId + directionId` 去重；保存方向 ID/标题/类型/关键词、代表论文、论文范围、加入时间和来源查询。
- 方向卡片支持“加入待办/已加入”；顶部操作区和桌面侧栏新增“待办”入口，右侧/底部面板支持移除、清空、打开原分析、跳转论文范围、刷新恢复、Escape、焦点循环和背景 `inert`。
- 新增 `lib/directionRelevance.ts`，综合关键词重叠、题名/摘要命中、关键词图邻接、引用支持、年份和元数据完整度；公式权重为 `0.30/0.15/0.15/0.15/0.10/0.15`。
- 方向范围写入 `direction` URL 参数，刷新后从结果方向重建 scope；论文页默认选择“与当前方向相关度”，显示 0–1 相对分数、匹配关键词和理由。
- 相关度排序先按规范 DOI/paper_id 去重，再按分数、关键词命中数、邻接、引用、年份、完整度、题名和 paper_id 稳定排序；无方向范围时排序选项禁用并说明。
- `PapersView` 拆分论文行、结果工具条和 scope 提示，保持所有 TSX 低于 380 行。
- API/前端版本更新为 `batch-31` / `0.31.0`，正式验收服务身份更新为 `batch-31-acceptance`。

**TDD 记录：**

- 首轮前端新增 5 项失败：论文/关键词/引用/核心论文仍全量展开、pagination helper 缺失、待办模块缺失、相关度模块缺失、方向卡片无待办入口。
- 第二轮新增 4 项失败：论文页未默认方向相关度、待办面板缺失、导航无待办入口、URL 不能恢复 direction scope。
- 修复过程中观察到 `PapersView.tsx` 492 行触发既有 380 行结构约束，随后拆出 `PaperListItem`、`PaperResultToolbar`、`PaperSelectionBanners` 并重跑结构测试。

**正式 8000 Web 实操：**

- `/api/health`：`ok / wenmai-api / batch-31 / production`；只监听 8000，5173/8043 未监听。
- demo 任务 `7e5bfbd3d349438b81c8862eec300ccd`：六视图、深链刷新、趋势 CSV、方向证据、加入待办、待办刷新恢复、论文范围与相关度排序通过。
- 真实三源任务 `014d80b4084f4ca5a45481c93adb029d`：`software testing`，2021–2026，每源 20 条，Crossref/OpenAlex/arXiv 各成功 20 条；60 条去重为 48 篇。
- 真实论文清单首屏 20/48，加载更多 20 条后达到 40/48，每页 50 通过；关键词首屏 30/200 并加载更多 30 条；核心论文 6/48 并查看更多 6 篇。
- 真实方向 6 个、相关论文 30 条；方向进入论文默认相关度排序，显示匹配关键词/理由/相对分数；真实引用图仅 5 节点 3 条边，引用表 12 条加载更多由组件契约和 18 条边夹具覆盖。
- 1440×900、1160×800、1024×768、768×1024、390×844 五档视口 × 六视图通过；390px 页面 `scrollWidth=390`，待办面板横向 `0–390px`。

**证据目录：**

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b2f-6571-7db0-9f76-e9ebd57f0dd2\batch31-live\
```

**验证：**

```text
npm test
64 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m pytest
575 passed, 1 warning

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**运行状态：**

- 正式服务：`http://127.0.0.1:8000`，Uvicorn PID `7584`；
- `/api/health`：`ok / wenmai-api / batch-31 / production`；
- 5173、8043 未监听。

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 30：最终审查遗留修复（三源版本）

**状态：** DONE

**完成时间：** 2026-12-13

**基线：** `995e729`

**实现：**

- `scripts/health.ps1` 要求 `runtime` 属性存在且严格等于 `production`；缺失 runtime、acceptance 和版本不匹配都拒绝复用。
- `start.ps1` / `start-backend.ps1` API 版本统一为 `batch-30`；脚本测试覆盖缺失 runtime、验收 runtime、旧版本和当前生产版本。
- 重试完成后前端从 `result.sources` 构造来源健康与来源 CSV，显示合并后的全部来源，并注明“本次仅重试 X；其余来源沿用重试前结果”。
- 公开 500 篇窗口按当前论文重算 venue `paper_count` 与 `average_citation_count`；501 篇边界和旧结果归一化均有回归。
- 代表论文全部落在公开窗口外的方向卡片会被移除；方向计数和 readiness 按当前公开窗口重建。
- 方向 `citation_edge_support` 只统计代表论文之间的引用边。
- 单来源 `DeadlineExceededError` 转为 `timed_out/deadline_exceeded`；其他成功来源保留并生成 `partial` 结果，`timed_out` 来源可手工重试。
- `/assets/*` 或已知静态扩展名缺失返回 404；只有 SPA 路由回退 `index.html`。
- `serialize_retry_snapshot()` 不再写入论文 `raw`/`source_records`，降低快照体积。
- Semantic Scholar 请求级 Key/repr 审查项不适用；该来源保持退役，不恢复执行器或凭据。

**TDD 记录：**

- 首轮 `test_batch30_contracts.py` 与 `test_start_scripts.py` 共 8 项失败，前端新增 1 项失败。
- 失败分别对应 venue 平均值、空方向卡片、incident edge 计数、单来源 deadline、缺失资源 HTML 回退、含 raw 快照、缺失 runtime 被接受、start-backend 旧版本和前端 helper 缺失。
- 修复后补充 deadline 错误文案与旧结果 normalized boundary，继续转绿。

**正式 8000：**

- `/api/health`：`ok / wenmai-api / batch-30 / production`；
- 正式服务 PID `32732`，仅 8000 监听；
- demo 任务 `36799c27ed704b8b9de08af16190695d` 完成六视图、方向、论文范围和 CSV；
- 真实三源任务 `f89cef8ed525487aa792eca678d9353d`：Crossref / OpenAlex / arXiv 各成功 5 条，15 条去重为 14 篇，任务 `completed`；
- 真实方向 6 个，覆盖 `emerging`、`bridging`、`foundational`；1440×900 与 390×844 页面检查通过；
- 六档视口 × 六视图共 36 项通过，来源健康固定三行。

**隔离浏览器验收：**

- 8043 假 fetcher 父任务 Crossref 成功、OpenAlex 限流；
- 重试后来源健康显示 Crossref + OpenAlex、“合并后的结果来源”和“本次仅重试 OpenAlex”；
- 来源 CSV 下载后包含 crossref、openalex 两行；
- 40 张截图断言、三视口 DOM 扫描、失败重试、CSV、分享恢复和抽屉可访问性通过。

**验证：**

```text
python -m pytest
575 passed, 1 warning

npm test
55 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

pyflakes / vulture / git diff --check
通过
```

**证据：**

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-live\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26b06-9486-7681-8c88-482d92535407\batch30-retry\
```

**后续交接：**

- 继续做 Crossref / OpenAlex / arXiv 大样本分页、年份覆盖、字段漂移和限流观察；
- OpenAlex 长 `Retry-After` 仍可能导致来源级 `rate_limited`，页面保留可重试状态；
- 结果 JSON 仍只公开前 500 篇，完整报告继续使用内部 PipelineResult；
- 单进程线程池与 Streamlit legacy 的下线策略不变。

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 29：移除 Semantic Scholar，保留三源运行

**状态：** DONE

**完成时间：** 2026-12-13

**基线：** `a38497c`

**实现：**

- 活动来源集中为 Crossref、OpenAlex、arXiv；搜索表单、来源选择、状态图表、CSV/报告、默认 demo 和文档统一为三源。
- 删除 `src/apis/semantic_scholar.py` 与 `tests/test_semantic_scholar.py`，清理 imports、aggregator fetcher、PipelineRunner 参数分支、S2 Key 字段、配置提示和 fixture 记录。
- `GET /api/capabilities` 只返回 `openalex_mailto_configured` 与三源 `sources`；OpenAlex mailto 礼貌池和稳定 User-Agent 保留。
- 历史 `semantic_scholar` 在任务/结果中保留 `retired=true`，前端只显示“已停用来源（历史记录）”和“仅保留历史记录，不再请求或重试”。
- `retry_failed` 只收集活动来源；仅历史来源失败时返回 `retry_unavailable`，混合失败时过滤历史来源。
- API/前端版本更新为 `batch-29` / `0.29.0`，验收假服务更新为 `batch-29-acceptance`。

**TDD 记录：**

- 先新增 `tests/test_batch29_contracts.py`，7 项全部失败：来源注册仍含 S2、旧请求仍被接受、版本仍为 batch-28、历史行无 `retired`、重试未过滤历史来源、适配器文件仍存在。
- 前端先新增 3 项失败契约，覆盖三源注册、搜索表单移除 S2/引用元数据开关、历史来源显示且不可重试；实现后转绿。

**真实网络与 Web：**

- 正式入口 `http://127.0.0.1:8000`，`/api/health = batch-29/production`，只监听 8000。
- 任务 `9b8a7bdbf30e4cc097ac4f38029a93c7`：`software testing`，2021-2026，每源 5 条：
  - Crossref：成功 5 条，约 1.72 ms；
  - OpenAlex：成功 5 条，约 3.46 ms；
  - arXiv：成功 5 条，约 1.86 ms；
  - 任务 `completed`，15 条记录去重为 14 篇。
- 页面、任务 JSON、能力接口和来源图表不再出现 Semantic Scholar 行或对应 429。
- 六档视口 × 六视图通过，来源健康固定三行；390px 页面无横向溢出。

**证据：**

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26ae9-f2f0-72e2-bf51-0a60153b838b\batch29\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26ae9-f2f0-72e2-bf51-0a60153b838b\batch29-live\
```

**验证：**

```text
python -m pytest
563 passed, 1 warning

npm test
54 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**运行状态：**

- 正式服务：`http://127.0.0.1:8000`，Uvicorn PID `20808`；
- `/api/health`：`ok / wenmai-api / batch-29 / production`；
- 5173、8043 未监听。

**后续交接：**

- 继续关注 Crossref/OpenAlex/arXiv 大样本分页、年份覆盖和字段漂移；
- OpenAlex 仍可能在上游限流，继续使用结构化 `rate_limited` 与可重试来源状态；
- Streamlit legacy、三源真实语料规模和更多年份窗口仍为后续任务。

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 26：单端口生产运行与分辨率 UI 修复

**状态：** DONE

**完成时间：** 2026-12-12

**基线：** `b97c801`

**实现：**

- FastAPI 8000 同时服务 React 构建产物与 `/api`；根路径、SPA 深链和 `/assets/*` 均返回 200，未知 API 保持 JSON 404。
- `start.ps1` 默认生产模式，比较前端源文件、配置和锁文件时间，构建缺失或过期时自动执行 `npm run build`，健康检查 `batch-26/production` 后只输出 `http://127.0.0.1:8000`。
- Vite 5173 改为 `-Dev` 显式启用，并明确标注“开发模式（非最终入口）”；兼容参数 `-ServeBuilt` 不再是正式启动要求。
- 工作区双列断点从 1280px 提升到 1360px；1024/1160/1280 使用单列，来源健康不再被 310px 侧栏挤压。
- 结果六 Tab 固定单行，每项最小 84×40px；窄屏只滚动 Tab 容器，页面本身不横向溢出。
- 来源健康使用容器查询，360px 以下状态标签折行；来源名称、计数和错误说明不再使用省略号裁切。
- 部分结果统一显示“部分来源完成”；`rate_limited` 显示“上游限流，稍后可重试”；只有无可用结果的终态失败显示“检索失败”。
- 重试按钮继续要求 `partial + failed source`，成功来源或无失败来源时不出现。
- API/前端版本更新为 `batch-26` / `0.26.0`，验收假服务版本更新为 `batch-26-acceptance`。

**TDD 记录：**

- 先新增 `tests/test_batch26_contracts.py`，观察到 3 项失败：API 仍为 `batch-25`、启动脚本默认仍绑定 Vite、前端包仍为 `0.25.0`。
- 前端先新增 4 项失败契约，实际失败于限流文案、单行 Tab 容器、来源健康折叠类名和部分结果限流提示；实现后前端 47 项全部通过。
- 单端口浏览器脚本首轮发现深链等待条件错误，修正后通过；旧 390px 扫描器随后发现内部 Tab 横向滚动被误判为页面越界，扫描器已区分页面溢出与容器滚动。

**单端口生产验证：**

- 默认 `.\start.ps1 -SkipInstall` 自动检测过期构建并执行 Vite build。
- 根路径 `/`、深链 `/workspace/results/job-26?view=citations`、构建静态资源均返回 200。
- `/api/health`：`ok / wenmai-api / batch-26 / production`。
- `/api/capabilities.sources`：Crossref、OpenAlex、Semantic Scholar、arXiv。
- 正式运行只监听 8000；5173 与 8043 均停止。

**浏览器验收：**

- 单端口离线 demo 任务 `5ed692daed314d6b88a0ee5dbbcc0c53`：六视图切换、`?job=<id>&view=citations` 刷新恢复、趋势 CSV 下载均通过。
- 视口矩阵：`1440×900`、`1280×800`、`1160×800`、`1024×768`、`768×1024`、`390×844`。
- 共 36 个“视口 × 视图”布局检查；Tab 顶部偏差均为 0，页面横向溢出、头部按钮重叠、区块越界均为 0。
- `1160x800-overview.png` 103,036 bytes；`1024x768-overview.png` 94,156 bytes，均为有效非空 PNG。
- 8043 假 fetcher 部分失败任务 `00739cd07a8c42c684f91441efb9f230`：Crossref 成功、OpenAlex `rate_limited`；页面显示“部分来源完成”“上游限流，稍后可重试”和“重试失败来源”，无“检索失败”。
- 受控矩阵 46 项检查、40 次截图断言，最小 PNG 42,277 bytes。

**验证：**

```text
cd code/frontend
npm test
47 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
626 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

**证据目录：**

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a269fc-ac4a-7342-9187-dece343dd801\batch26\
```

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 25：运行入口隔离与正式后端恢复

**状态：** DONE

**完成时间：** 2026-12-12

**基线：** `ec33b50`

**根因：**

- 8000 的实际监听进程是 `python scripts\batch23_acceptance_server.py --port 8000`，不是正式 Uvicorn 后端；
- 该假服务只注册 Crossref/OpenAlex，因此四源页面检索报 `缺少数据源执行器: semantic_scholar, arxiv`；
- 旧 `health.ps1` 只校验 `status=ok` 和 `service=wenmai-api`，而假服务复用同一服务名，导致 `start.ps1` 错误复用；
- `RESUME_CHECKPOINT.md` 曾把假 fetcher 的 8000 命令写成“FastAPI 生产入口”，扩大了误操作风险。

**实现：**

- 终止并确认原 PID 45004 的假服务释放 8000；正式后端改用 `start-backend.ps1` / Uvicorn 启动。
- 假 fetcher 服务硬禁用 8000/5173，默认 8043；新增启动前端口探测、非验收占用明确报错、已运行验收服务识别。
- 验收服务和浏览器验收脚本都要求 `runtime=acceptance`；`npm run acceptance:browser` 不能在正式后端上运行。
- `/api/health` 增加 `runtime=production|acceptance`；正式 API 版本更新为 `batch-25`。
- `/api/capabilities` 增加实际注册的 `sources`，正式入口返回 Crossref、OpenAlex、Semantic Scholar、arXiv，且不泄露 Key。
- PowerShell health 同时校验服务名、运行时和精确版本；8000 被旧版、验收版或其他进程占用时记录 PID/命令并拒绝覆盖。
- 429 来源统一为 `error_code=rate_limited`、`retryable=true`，前端显示中文限流和重试提示。
- 新增 `frontend/scripts/batch25-live-search.mjs` 与 `npm run acceptance:live-search`，通过 5173 实际发起四源小样本检索并保存 JSON/截图。

**TDD 记录：**

- 先新增 `tests/test_batch25_contracts.py`，观察到 9 项失败：验收端口无守卫、main 不接受参数、占用检测缺失、health 无 runtime、capabilities 无 sources、create_app 无版本/身份参数。
- 再新增 429 结构化错误测试并观察到实际 `error_code=job_failed` 后修复为 `rate_limited`。
- 前端先新增 `tests/acceptance-target.test.mjs`，观察到守卫模块缺失；补全后新增限流中文提示契约。

**真实浏览器检索：**

- 入口：`http://127.0.0.1:5173`，代理到正式 `http://127.0.0.1:8000`；
- 查询：`software testing`，2021–2026，每源 5 条，关闭引用元数据；
- 任务 `7b8c01f33d8042cf990489d24213ff29`：`partial`，10 篇去重论文；
- Crossref 成功 5 条；arXiv 成功 5 条；
- OpenAlex 与 Semantic Scholar 返回 429，均显示 `rate_limited`、可重试；
- 页面无“缺少数据源执行器”，部分失败后可继续查看结果并使用离线/重试路径。

**验证：**

```text
cd code/frontend
npm test
43 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ..
python -m pytest
622 passed, 1 warning

python -m compileall src web app.py
exit 0

cd ..
git diff --check
exit 0
```

**运行状态：**

- 正式后端：`http://127.0.0.1:8000`，Uvicorn PID 32532，命令不含 `acceptance_server`；
- Vite：`http://127.0.0.1:5173`，PID 47444；
- `/api/health`：`ok / wenmai-api / batch-25 / production`；
- `/api/capabilities.sources`：四源完整。

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 27：上游限流可靠性、来源配置与真实小样本验收

**状态：** DONE

**完成时间：** 2026-12-12

**基线：** `736b541`

**实现：**

- OpenAlex 请求增加稳定 `Wenmai-Research-Atlas/0.27` User-Agent，并在服务端存在 `OPENALEX_MAILTO` 时加入礼貌池 `mailto` 参数。
- `/api/capabilities` 新增 `openalex_mailto_configured`；S2 继续返回 `semantic_scholar_key_configured`、匿名推荐 20 条和限流说明，公开响应不包含邮箱或 Key。
- 任务错误脱敏同时处理请求密钥、`S2_API_KEY` 和 `OPENALEX_MAILTO`，避免上游 URL/异常文本泄露配置。
- `PipelineRunner` 默认按 250ms 错峰启动来源，四源最多增加约 0.75 秒，并在启动前继续检查绝对 deadline 和取消信号。
- 聚合器最终 429 写入 `error_code=rate_limited`；来源级 `retryable=true`；部分成功保持 `partial`。
- 全部来源均限流时任务级错误码为 `rate_limited`，前端错误标题为“上游限流”，不再显示整页“检索失败”。
- 来源健康将限流来源徽标显示为“上游限流”，并紧凑显示 OpenAlex mailto、S2 Key 配置状态和匿名 20 条建议。
- 正式 live-search 脚本改为默认调用 `http://127.0.0.1:8000`，保存能力配置、逐源响应、浏览器文案检查和截图。
- API/前端版本更新为 `batch-27` / `0.27.0`，验收假服务版本更新为 `batch-27-acceptance`。

**TDD 记录：**

- 先新增 `tests/test_batch27_contracts.py`，观察到 4 项失败：OpenAlex 无 `mailto`、无 `openalex_mailto_configured`、聚合器 429 无 `error_code`、`PipelineRunner` 不接受错峰参数。
- 再新增错误脱敏与全限流任务级契约，分别观察到邮箱原样进入错误文本、全限流错误仍为 `job_failed`。
- 最后新增 OpenAlex 普通传输异常契约，观察到带 `mailto` 的连接错误原样穿透；适配器改为返回不含 URL 的结构化错误。
- 前端先新增 3 项失败契约，分别观察到限流徽标仍为“失败”、缺少 OpenAlex/S2 配置状态、全限流错误标题仍为“检索失败”；实现后转绿。

**真实网络与浏览器：**

- 正式入口 `http://127.0.0.1:8000`，`/api/health = batch-27/production`，只监听 8000。
- 系统代理探测：Python 默认使用系统代理 `127.0.0.1:7890`；该路径 OpenAlex 返回 `429 Retry-After=40902`，S2 返回 429 且无 `Retry-After`。
- 设置 `NO_PROXY` 绕过学术 API 代理后，OpenAlex、Crossref、arXiv 直连返回 200；S2 仍返回 429。
- 正式浏览器任务 `7afc63d554654dafbaac78bcec4534fa`，查询 `software testing`，2021–2026，每源 5 条，关闭引用元数据：
  - Crossref：成功 5 条，约 1.18 ms；
  - OpenAlex：成功 5 条，约 2,447 ms；
  - Semantic Scholar：429，`error_code=rate_limited`，`retryable=true`，约 1,796 ms；
  - arXiv：成功 5 条，约 0.90 ms；
  - 任务 `partial`，去重后 14 篇，重复率 6.7%。
- 浏览器检查：`partial_completion_visible=true`、`rate_limit_copy_visible=true`、`retry_failed_visible=true`；页面没有“检索失败”。
- 证据目录：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26a2e-68cb-7110-8bc3-9d7c02d4c878\batch27-live\
```

**验证：**

```text
cd code
python -m pytest
634 passed, 1 warning

python -m compileall src web app.py
exit 0

cd frontend
npm test
49 passed

npm run typecheck
exit 0

npm run build
exit 0

cd ../..
git diff --check
exit 0
```

**Batch 28 交接：**

- 下一阶段优先做“新兴方向与相关论文推荐”的真实小样本闭环：以趋势增长、关键词图中心性、引用覆盖和代表论文为证据，输出可解释的新兴方向卡片。
- 推荐卡片应明确区分“关键词热度”“增长信号”“引用证据不足”，并允许从方向直接筛选相关论文。
- 真实样本建议继续保留 S2 429 证据；若获得 `S2_API_KEY`，比较匿名与认证模式下同一查询的来源覆盖、延迟和推荐稳定性。
- 当前推荐仍为启发式趋势线索，不声称自动发现研究空白；大规模方向和人工相关性评估留到后续验收。

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。

### Batch 28：新兴方向、交叉方向与相关论文推荐

**状态：** DONE

**完成时间：** 2026-12-12

**基线：** `9099b14`

**实现：**

- 新增 `src/analysis/direction_recommendation.py`，从趋势、关键词图、引用图和当前论文生成 `emerging`、`bridging`、`foundational` 三类可解释方向。
- 每个方向包含稳定 ID、关键词、趋势/中心性/引用/共现证据、原因、代表论文、相关论文、线索强度和数据边界。
- 新兴方向由新兴/上升关键词驱动；交叉方向要求共现两端达到当前图中心性门槛；基础方向要求稳定关键词具备覆盖、中心性和引用证据。
- 相关论文按关键词重叠、图邻接、引用支持、年份和元数据完整度稳定排序，排除代表论文、重复 `paper_id` 与重复 DOI，并给出中文匹配理由。
- 空趋势、空图、空引用图、低质量过滤后的空论文集合均不崩溃；引用图缺失只把引用信号降为论文元数据或 0。
- `PipelineResult`、结果 JSON、Pydantic `ResultResponse` 与 TypeScript `SearchResult` 同步增加 `direction_recommendations` 和 `diagnostics.direction_readiness_messages`。
- React 选题页升级为“方向发现”，固定三类分组；方向可展开关键词证据、判断依据、数据边界、代表论文和相关论文，并显示 DOI。
- “筛选到论文”把代表论文和相关论文收敛为方向范围；论文视图显示方向名称/关键词，并允许清除范围。
- 旧任务没有方向字段时继续展示原有单关键词 `suggestions`，不破坏历史结果恢复。
- API/前端版本更新为 `batch-28` / `0.28.0`。

**TDD 记录：**

- 先新增 `tests/test_batch28_recommendations.py`，首次运行 6 项全部失败：方向模块缺失，API 结果无 `direction_recommendations`。
- 前端先新增方向发现契约，首次失败于 `directionScope.ts` 不存在；实现后新增论文范围筛选契约。

**Web 与真实验收：**

- demo 在正式 8000 单端口完成三类分组、证据展开、相关论文和论文范围跳转。
- 真实查询 `software testing`，2021–2026，每源 5 条；任务 `9f62272ba99a408897919f3e0429e014` 为 `partial`，14 篇去重论文。
- Crossref / OpenAlex / arXiv 成功，Semantic Scholar 返回结构化 `rate_limited`；页面保留“上游限流”和“重试失败来源”。
- 方向 6 个，覆盖三类；相关论文 25 条；1440×900 与 390×844 均完成方向展开、理由/DOI 和论文范围检查，移动端无横向溢出。
- 证据目录：

```text
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28\
C:\Users\JJ\.codex\visualizations\2026\12\12\01a26aa1-621e-7cf2-8b32-c2a5c5195b0f\batch28-live\
```

**验证：**

```text
python -m pytest
640 passed, 1 warning

npm test
51 passed

npm run typecheck
exit 0

npm run build
exit 0

python -m compileall src web app.py
exit 0

git diff --check
exit 0
```

**运行状态：**

- 正式服务：`http://127.0.0.1:8000`，Uvicorn PID `37488`；
- `/api/health`：`ok / wenmai-api / batch-28 / production`；
- 5173、8043 未监听。

**审查记录：**

按要求未创建 Reviewer/子代理，未执行 `git push`。
