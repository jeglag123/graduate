# 阶段 B 技能盘点

**探测日期：** 2026-12-14

**探测范围：** 当前宿主实际暴露的 `SKILL.md` 元数据、技能目录入口、最小冒烟任务和运行依赖。

**判定规则：** 只读取技能说明不算可用；本表 `smoke_result` 记录实际命令或文件产物摘要。不可用与部分可用均保留明确回退，不在同一失败路径上反复盲试。

## 1. 阶段 B 主技能与冒烟结果

| category | actual_name | available | smoke_task | smoke_result | fallback | updated_at |
|---|---|---|---|---|---|---|
| 计划分解 | `writing-plans` | 可用 | 将 B0 验收约束拆成 `STATE.md` 的阶段、写入边界、暂停门禁和四段交接块，并用 `verify.py` 检查必需段落。 | `STATE.md` 已生成，包含阶段 B、B0、允许目录、暂停门禁和“完成项 / 未完成项 / 风险 / 下一批前提”；结构由 `verify.py` 复核。证据：本文件第 1 节与 `thesis/plan/STATE.md`。 | 直接采用任务卡中的输入、输出、验收判据和暂停门禁，不额外生成计划文件。 | 2026-12-14 |
| 文献检索 | `literature-review` | 可用，受上游限流影响 | 用查询 `literature trend analysis` 对 Crossref、OpenAlex、arXiv 各做 1 条只读检索；arXiv 精确短语 0 条后按技能规则把检索式放宽为 `all:"trend analysis" AND all:literature`。 | 2026-12-14T09:29:13Z：Crossref HTTP 200，命中总数 8,043,871，返回 DOI `10.38192/1.10.1.ac25.ab.083`；OpenAlex HTTP 429；arXiv 精确短语总数为 0，放宽后总数 26，首条为 `2001.02433v4`。证据：本文件第 3.1 节命令与结果摘要。 | OpenAlex 429 时保留失败状态，使用 Crossref/arXiv 继续小样本；正式检索必须记录查询、时间、数量、去重和筛选理由，不伪造三源全部成功。 | 2026-12-14 |
| 元数据核对 | `nature-ref-verifier` | 可用 | 按“DOI 最先核验”规则请求 Crossref 核验上述 DOI，并比对题名、作者和年份。 | `literature-review/scripts/verify_citations.py` 返回 registered 1、unresolved 0、metadata unavailable 0；Crossref 题名为 `10-year Trend Analysis of Vaping Behaviours in Teens and Young Adults in the UK – A Literature Review`，年份 2025，作者含 Aravind A、Raja A、Tamiselvi VR。证据：本文件第 3.2 节。 | 若 DOI 无 Crossref 记录，降级为 OpenAlex/arXiv/DBLP 标题与作者核对；仍不可核验则不得写入 `refs_verified.csv` 或正文。 | 2026-12-14 |
| 图分析 | `networkx` | 可用，基础 API 通过 | 构造 A→B→C→A 的三节点有向图，计算强连通性与 PageRank。 | 本机 NetworkX 3.6.1 返回 3 节点、3 边、强连通 `true`，三节点 PageRank 均为 0.333333。技能说明目标版本为 3.7，基础 API 通过；高级或 3.7 专属 API 在首次使用前复核。证据：本文件第 3.3 节。 | 若所需算法与 3.6.1 不兼容，使用项目 Python 依赖中的 NetworkX 并加最小回归；不得直接升级全局环境。 | 2026-12-14 |
| 科学可视化 | `scientific-visualization` | 可用，中文渲染通过 | 使用技能的 `style_presets` 和 matplotlib 生成 89 mm × 60 mm 中文折线图，写 UTF-8 数据标签并检查输出图像。 | 本机 matplotlib 3.9.2 成功生成 700×472 RGBA PNG，35,451 bytes；Microsoft YaHei 中文标题、坐标和图例正常显示，图像非空。技能示例固定 matplotlib 3.11.2，正式图表需锁定实际运行版本。证据：本文件第 3.4 节。 | 若技能导出器要求未安装的固定版本，先用本机 matplotlib 生成同一数据和编码的 PNG/SVG，并保留脚本、源数据和版本；不得仅凭截图判断科学含义。 | 2026-12-14 |
| 概念图像 | `generate-image` | 不可用，仅 dry-run 通过 | 列出 Gemini 图像模型，并对“无文字抽象文献网络概念图”执行 `--dry-run` 请求构造。 | OpenRouter 在线目录返回 8 个匹配模型；dry-run 生成 `google/gemini-3.1-flash-image`、512、1:1 请求且未计费。当前 `OPENROUTER_API_KEY` 不存在，未执行真实图像生成，因此不算可用的生成式图像能力。证据：本文件第 3.5 节。 | 概念图不是论文必需项。确需图像时，由用户在当前进程或未跟踪 `.env` 提供 Key 后再冒烟；结构图优先 Mermaid/Graphviz，数据图使用 matplotlib，界面图只使用真实截图。 | 2026-12-14 |
| Word/文档 | `documents`（宿主别名 `documents:documents`） | 部分可用 | 使用 bundled Python 3.12.16 与 python-docx 1.2.0 创建最小 DOCX，重新打开并检查 OOXML ZIP 必需部件；随后按技能入口尝试渲染。 | DOCX 36,732 bytes、17 个 ZIP 部件，`[Content_Types].xml` 与 `word/document.xml` 存在，标题和正文可重新读取。渲染器因 `soffice.exe` 不在 `PATH` 返回 `FileNotFoundError`，所以创建与结构检查可用，逐页视觉渲染不可用。证据：本文件第 3.6 节。 | 在 LibreOffice 安装前只做 python-docx/OOXML 结构检查，不声称完成页面视觉验收；最终交付前安装 LibreOffice 并逐页查看渲染 PNG。 | 2026-12-14 |
| 完成前验证 | `verification-before-completion` | 可用 | 在提交前重新运行 `python thesis/tools/verify.py`，并随后检查 `git diff --check`、暂存范围和提交后工作树。 | 2026-12-14 实测 `OK=22`、`PENDING=3`、`ERROR=0`，PowerShell `$LASTEXITCODE=2`；它表示骨架有效但参考文献表、证据表和正文尚未就绪。错误测试返回 1，非“结构性未就绪”不用 2 掩盖。证据：本文件第 3.7 节与最终 Git 收口记录。 | 技能不可用时直接运行仓库测试、`verify.py`、链接/安全扫描和 Git 状态检查，保留命令输出；不以“看起来正确”代替证据。 | 2026-12-14 |

## 2. 已发现但未选为 B0 主入口

| actual_name | 探测位置 | 当前判断 | 不选原因与后续路由 |
|---|---|---|---|
| `nature-academic-search` | `C:\Users\JJ\.codex\skills\nature-academic-search\SKILL.md` | 路由技能存在，未完成其 MCP 工具链冒烟 | 该技能要求先加载 manifest、核心 MCP 工具清单和对应 workflow；B0 已有 Crossref/arXiv 直连成功证据，避免把未暴露的 MCP 路由误报为可用。后续若使用，必须从 manifest 重新探测。 |
| `citation-management` | `C:\Users\JJ\.codex\skills\citation-management\SKILL.md` | 技能文件存在，本批未选 | 元数据冒烟已由 `nature-ref-verifier` 的 DOI-first 流程完成；后续需要 BibTeX/CSL 转换时再读取并单独冒烟。 |
| `matplotlib` | `C:\Users\JJ\.codex\skills\matplotlib\SKILL.md` | 技能文件存在，本批未选 | 科学可视化主入口已覆盖中文渲染；仅当需要专门图表 API 指导时再读取，避免重复技能路由。 |
| `office-academic-skill` | `C:\Users\JJ\.codex\skills\office-academic-skill\SKILL.md` | 技能文件存在，本批未选 | Word 创建主入口使用宿主 `documents`；Office 学术模板能力留到模板或版式任务时重新探测。 |

## 3. 冒烟凭据与可复现记录

### 3.1 文献检索

```powershell
# Crossref
# GET https://api.crossref.org/works?query.bibliographic=literature+trend+analysis&rows=1
# OpenAlex
# GET https://api.openalex.org/works?search=literature+trend+analysis&per-page=1
# arXiv（精确短语）
# GET https://export.arxiv.org/api/query?search_query=all:"literature trend analysis"&max_results=1
# arXiv（放宽检索式）
# GET https://export.arxiv.org/api/query?search_query=all:"trend analysis" AND all:literature&max_results=1
```

结果已写入第 1 节。临时 JSON 只作为当次证据，位于被忽略的 `thesis/.tmp/b0/`，B0 结束前删除；保留的事实、时间、数量和失败状态以本文件为准。

### 3.2 元数据核对

```powershell
python "C:\Users\JJ\.codex\skills\literature-review\scripts\verify_citations.py" `
  "thesis\.tmp\b0\citation-smoke.md" `
  -o "thesis\.tmp\b0\citation-verify.json"
```

输入 DOI：`10.38192/1.10.1.ac25.ab.083`。输出摘要：`Registered: 1; unresolved: 0; metadata unavailable: 0`。该检查只证明 DOI 注册和 Crossref 元数据可取得，不证明文献内容支持某个论点，也不替代撤稿检查。

### 3.3 图分析

冒烟图为 `A -> B -> C -> A`，所有边权重 1.0；NetworkX 3.6.1 的 `is_strongly_connected` 与 `pagerank` 返回结构符合手算结果。正式引用图必须先定义节点、边方向、权重语义、样本窗口和缺失端点，不能把中心性解释为统计显著性。

### 3.4 科学可视化

冒烟图只用于能力检查，不是论文实验图。使用 Microsoft YaHei；`matplotlib.font_manager.findfont(..., fallback_to_default=False)` 实际解析到 `C:\Windows\Fonts\msyh.ttc`，渲染结果人工查看未发现缺字。正式图必须保留源数据、转换脚本、样本量和缺失值说明。

### 3.5 概念图像

```powershell
python "C:\Users\JJ\.codex\skills\generate-image\scripts\generate_image.py" --list-models gemini
python "C:\Users\JJ\.codex\skills\generate-image\scripts\generate_image.py" `
  "Abstract network of connected documents, editorial scientific illustration, no text" `
  --aspect-ratio 1:1 --resolution 512 --dry-run
```

模型发现和请求构造成功不等于生成成功；由于无 Key，本批明确不使用生成式概念图。

### 3.6 Word/文档

创建冒烟使用 bundled Python：

```text
C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1213-634-0_26.1213.634.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe
```

python-docx 版本为 1.2.0。创建、重新打开和 OOXML 部件检查通过；`render_docx.py` 的失败原因是 `LibreOffice soffice.exe was not found on PATH`，因此逐页视觉渲染仍是后续依赖门禁。

### 3.7 完成前验证

最终以 `python thesis/tools/verify.py` 的退出码和输出为准：B0 为 `2`，结构错误为 `1`，全部论文文件就绪后才为 `0`。本批实测摘要为 `OK=22 / PENDING=3 / ERROR=0`，PowerShell `$LASTEXITCODE=2`。`verification-before-completion` 只接受当前提交前重新执行的结果，不复用旧输出。

## 4. 环境与版本边界

- 系统 Python：3.12.1，`F:\python\python.exe`。
- bundled Python：3.12.16；python-docx 1.2.0。
- 系统 Python：matplotlib 3.9.2、NetworkX 3.6.1、Pillow 12.2.0；系统 Python 未安装 python-docx。
- 中文字体：Microsoft YaHei、SimHei、SimSun、KaiTi 均实际存在；本批中文图使用 Microsoft YaHei。
- Node.js 22.14.0、npm 10.9.2、uv 0.11.32 可用。
- `mmdc`、`dot`、`pandoc`、`soffice` 当前不可用。
- `OPENROUTER_API_KEY` 当前不存在；未执行任何计费图像请求。

## 5. 后续使用规则

1. 正文或图表任务开始前重新读取本文件；技能版本、名称或宿主路径变化时只更新本文件。
2. 文献检索失败必须保留逐源状态；“部分完成”不得改写为三源成功。
3. 参考文献只使用实际核验且 `verified=true` 的记录；DOI 可解析不证明论点支持。
4. 生成式图像只可用于非数据概念示意；不得表达实验数据、系统真实结构或界面状态。
5. Word 最终交付前必须完成逐页视觉检查；LibreOffice 不可用时只能报告结构性通过，不能声称版式验收完成。
