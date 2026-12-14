# 论文工作区构建说明

**阶段：** B

**当前批次：** B0 论文工作区骨架与能力盘点

**更新时间：** 2026-12-14

本文件只记录论文目录职责、B0 环境状态、校验入口和未来构建入口占位。B0 不实现 B11 的 DOCX 构建逻辑，也不生成论文正文或正式图表。

## 1. 目录职责

```text
thesis/
├── plan/                 论文阶段状态、技能清单和后续任务卡
├── refs/                 核验后的参考文献记录
├── data/                 数字证据和实验数据
├── content/              章节 Markdown 正文
├── figures/              正式图表源文件与导出图
├── tools/                只读校验与后续构建辅助脚本
└── README-build.md       目录、环境、校验和构建入口说明
```

- `plan/STATE.md` 是阶段 B 论文进度的唯一状态源。
- `plan/skills-inventory.md` 记录宿主实际技能名称、可用性、冒烟、回退和更新时间。
- `refs/refs_verified.csv` 与 `data/evidence.csv` 在后续批次创建；B0 不生成空表冒充已完成。
- `content/`、`refs/`、`data/` 和 `figures/` 当前只用 `.gitkeep` 保留目录。

## 2. B0 环境状态

| 项目 | 当前事实 | 可用性 |
|---|---|---|
| 系统 Python | 3.12.1，`F:\python\python.exe` | 可用 |
| bundled Python | 3.12.16，OpenAI Codex Primary Runtime | 可用 |
| python-docx | bundled Python 内 1.2.0；系统 Python 未安装 | 文档创建可用 |
| matplotlib | 3.9.2，系统 Python | 可用 |
| NetworkX | 3.6.1，系统 Python | 基础图算法可用 |
| Pillow | 12.2.0，系统 Python | 图像检查可用 |
| 中文字体 | Microsoft YaHei、SimHei、SimSun、KaiTi | 可用；中文图冒烟通过 |
| Node.js / npm | 22.14.0 / 10.9.2 | 可用 |
| uv | 0.11.32 | 可用 |
| mermaid-cli `mmdc` | 未找到 | 不可用 |
| Graphviz `dot` | 未找到 | 不可用 |
| Pandoc | 未找到 | 不可用 |
| LibreOffice `soffice` | 未找到 | Word 逐页渲染不可用 |
| OpenRouter 图像凭据 | `OPENROUTER_API_KEY` 不存在 | 生成式概念图不可用 |

实际情况与冒烟摘要见 [技能盘点](plan/skills-inventory.md)。

## 3. 当前依赖缺口

1. 结构图：当前不能直接渲染 Mermaid 或 Graphviz。需要时优先安装 `@mermaid-js/mermaid-cli` 或 Graphviz，并把源文件与渲染命令保存在 `thesis/`；B0 不修改全局环境。
2. 文档转换：当前没有 Pandoc。若后续采用 Markdown → DOCX/PDF 流程，需要安装 Pandoc，并单独验证公式、交叉引用和中文字体。
3. Word 视觉验收：当前没有 LibreOffice，`documents` 的 `render_docx.py` 会因缺少 `soffice.exe` 失败。创建与 OOXML 结构检查可用，但逐页版式验收必须在安装后重新执行。
4. 生成式概念图：当前无 OpenRouter Key，只验证了模型目录和 dry-run 请求。概念图不是必需交付，未获凭据时不得把 dry-run 当作生成成功。
5. 构建 Python：系统 Python 没有 python-docx。后续若不以 bundled Python 运行构建，应在 `thesis/` 隔离环境安装明确的 `python-docx==1.2.0`，不要把依赖写入全局环境变量。

可选的安装建议（仅作为后续人工决定，不由 B0 执行）：

```powershell
winget install --id Graphviz.Graphviz -e
npm install --global @mermaid-js/mermaid-cli
winget install --id JohnMacFarlane.Pandoc -e
winget install --id TheDocumentFoundation.LibreOffice -e
```

## 4. 校验入口

B0 当前校验命令：

```powershell
python thesis/tools/verify.py
```

退出码：

- `0`：全部结构与后续论文数据已就绪。
- `2`：B0 骨架有效，但 `refs_verified.csv`、`evidence.csv` 或正文等后续文件未就绪。
- `1`：目录、状态、技能清单、CSV 表头、禁用词、引用 key 或证据标记存在错误。

B0 的实测结果是 `OK=22`、`PENDING=3`、`ERROR=0`，PowerShell `$LASTEXITCODE=2`；三个 `PENDING` 为参考文献表、证据表和正文尚未创建。工具为只读校验，不创建文件；缺未来文件时输出 `PENDING`，不伪装为全部通过。

后续约定：

- 参考文献正文标记使用 `[@key]`，`key` 必须存在于 `refs_verified.csv` 且 `verified=true`。
- 数字证据标记使用 `[E:evidence_id]`，并指向 `data/evidence.csv` 中同一 `evidence_id`。
- `refs_verified.csv` 基础表头：`key,title,authors,year,doi,venue,source,source_id,verified,verified_at,query_url`。
- `evidence.csv` 基础表头：`evidence_id,metric,value,unit,source_file,locator,collected_at`。

## 5. 未来构建入口占位

- `thesis/build_docx.py`：尚未创建，留待 B11 定义。B0 不写实现细节。
- 未来构建输入：`content/`、`refs/refs_verified.csv`、`data/evidence.csv` 和 `figures/`。
- 未来构建前置条件：`python thesis/tools/verify.py` 返回 `0`，没有禁用词、悬空引用或未标注数字。
- 未来交付检查：DOCX 生成后按 `documents` 技能要求逐页渲染，检查中文字体、分页、表格、图注、交叉引用和参考文献版式。
- 当前没有正式论文 DOCX、PDF 或交付成品。
