# 文脉 / Research Atlas

[用户手册](doc/USER_GUIDE.md) · [5 分钟演示脚本](doc/DEMO_SCRIPT.md) · [项目当前状态](doc/PROJECT_STATUS.md)

文脉把分散在 Crossref、OpenAlex 和 arXiv 的学术记录整理成一条可核查的研究脉络，帮助本科生和研究生快速判断一个方向是否活跃、由哪些关键词和论文支撑、下一步值得读什么。

它解决的不是“替人直接写论文”，而是检索之后最难核查的那一步：把多源论文统一、去重、分析，并让趋势、引用和候选方向都能回到真实来源与代表论文。

## 核心能力

- 三源并行检索、统一论文模型、质量门、保守去重和来源追踪。
- 年度趋势、新兴关键词、关键词共现、引用网络与核心论文。
- 新兴、交叉、基础三类方向线索，附证据、代表论文和相关论文理由。
- 方向进入论文范围、可解释相关度排序、浏览器本地待办 v2。
- 论文筛选与详情、批量 BibTeX、单篇 GB/T 7714-2015 引用复制。
- Markdown/CSV 报告、各分析视图 CSV、带当前视图的分享链接。
- 移动端触底加载、无 observer 手动降级和触摸下拉刷新。
- 离线 demo；断网时仍可完成主要功能演示。

## 六个分析视图

| 视图 | 适合回答的问题 |
|---|---|
| 概览 | 当前结果有多少论文、来源是否健康、核心论文是什么？ |
| 趋势 | 年度产出如何变化，哪些窗口数据不足？ |
| 关键词 | 哪些词在增长，共现关系和中心性如何？ |
| 引用 | 当前样本内有哪些可核查的引用边和未匹配记录？ |
| 选题 | 哪些方向具有新兴、交叉或基础证据，相关论文是什么？ |
| 论文 | 如何筛选、阅读、勾选导出和复制标准引用？ |

## 技术架构

```text
React + TypeScript 工作台
          │  /api
          ▼
FastAPI + 后台任务 + 单端口静态服务
          │
          ▼
Crossref / OpenAlex / arXiv
          │
          ▼
统一模型 → 质量门 → 去重 → 分析 → JSON / Markdown / CSV
```

- 前端：React、TypeScript、Vite、Tailwind CSS、Recharts。
- 后端：Python、FastAPI、Uvicorn、后台任务和本地结果持久化。
- 数据：Crossref、OpenAlex、arXiv 三个活动来源；Semantic Scholar 不参与新检索。
- 交付：`http://127.0.0.1:8000` 同时服务 React 构建产物和 `/api`，不需要另开前端端口。

## 三步启动

### 1. 准备环境

安装 Python 3.11+、Node.js 22+ 和 npm。PowerShell 是推荐终端。

### 2. 安装依赖

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
python -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

### 3. 启动并打开

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
$env:OPENALEX_MAILTO = "your-contact@example.com"
$env:NO_PROXY = "api.openalex.org,api.crossref.org,export.arxiv.org"
.\start.ps1 -SkipInstall
```

浏览器打开 <http://127.0.0.1:8000>。健康检查可访问 <http://127.0.0.1:8000/api/health>。

`OPENALEX_MAILTO` 可选。若系统代理导致学术 API 受限，可先保留 `NO_PROXY`；不要把真实邮箱或密钥提交到仓库。

## 离线演示

在首页右侧点击“打开离线演示”。系统使用仓库内 fixture 完成任务、去重、趋势、图谱、方向推荐和报告生成，不访问外部学术 API。

离线任务会显示“离线演示数据”标识。它适合断网、答辩彩排和界面回归，但不能替代真实三源检索证据。

## 手机与内网访问

界面已按 `390×844` 等移动视口验收，手机可使用触底加载、下拉刷新和 `/mobile` 连接自检。

正式 `start.ps1` 默认只监听 `127.0.0.1`，因此同一局域网内的手机不能直接访问。可信内网临时演示时显式使用 `-Lan`：

```powershell
cd "F:\vscode code\毕业设计\云端api选题\code"
.\start.ps1 -Lan -SkipInstall
```

脚本会识别实际内网 IPv4，打印手机工作台与 `/mobile` 自检页 URL，并尝试在 `code/.tmp/wenmai-mobile-qr.png` 生成二维码。若 Windows 网络配置文件为“公用”，入站访问可能被防火墙拦截；需要改为“专用”并按文档临时放行 TCP 8000。

项目没有账号和权限系统，只应在可信局域网短时使用。完整步骤、管理员防火墙命令、代理/端口排错树和 `cloudflared` 临时备用方案见 [手机与可信局域网访问](doc/MOBILE_ACCESS.md)。

## 常见问题

### 为什么结果显示“部分来源完成”？

成功来源会继续生成可用结果，失败来源保留结构化错误。打开来源健康查看原因；限流或瞬时失败可点击“重试失败来源”，系统只重试失败来源。

### 为什么某个来源是 0 条？

可能是空结果、质量门过滤、限流、超时或网络策略限制。不要把它统一理解为“没有论文”，应查看来源状态、过滤计数和错误码。

### 断网还能演示吗？

可以。点击“打开离线演示”，六视图、方向、论文详情、导出与移动端交互仍可展示；真实 API 状态需在联网环境复核。

### 待办保存在哪里？

方向待办只保存在当前浏览器 `localStorage`，不上传服务器。更换浏览器、设备或清理站点数据后不会自动同步。

### 为什么 GB/T 引用缺少卷、期或页码？

系统只输出统一论文模型中真实存在的字段。上游没有提供卷、期、页码或出版社时，不会推测或补造。

### 为什么手机打不开电脑上的页面？

默认服务只绑定本机回环地址。请确认电脑和手机在同一可信网络，使用 `.\start.ps1 -Lan -SkipInstall` 启动，再按 [手机与可信局域网访问](doc/MOBILE_ACCESS.md) 检查二维码、防火墙、网络配置文件和端口占用。

## 文档导航

| 文档 | 用途 |
|---|---|
| [用户手册](doc/USER_GUIDE.md) | 从启动到六视图、导出、待办、移动端与排错的逐步操作 |
| [手机与内网访问](doc/MOBILE_ACCESS.md) | `-Lan`、二维码、防火墙、代理、端口和临时隧道说明 |
| [5 分钟演示脚本](doc/DEMO_SCRIPT.md) | 答辩现场的时间、点击路径和可见结果 |
| [项目当前状态](doc/PROJECT_STATUS.md) | 当前阶段、批次、测试和交接事实 |
| [最终验收记录](doc/FINAL_ACCEPTANCE.md) | 任务号、证据目录、视口矩阵和验收边界 |
| [代码与 API 说明](code/README.md) | 模块、接口、数据契约和运行入口 |
| [设计系统](DESIGN.md) | 视觉、交互和可访问性规范 |
| [产品定义](PRODUCT.md) | 用户、价值、成功标准和明确非目标 |
| [文档索引](doc/DOC_INDEX.md) | 活动文档、职责和归档入口 |

仓库：<https://github.com/jeglag123/graduate>
