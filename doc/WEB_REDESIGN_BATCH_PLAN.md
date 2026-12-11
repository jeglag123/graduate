# 文脉 Web 重构 Batch 计划

> **执行方式：** Batch 13-17 各使用独立 Codex 对话，模型固定为 `deepseek-v4.1-flash`，思考档位 `ultra`。严格顺序执行，前一批提交并通过总调度员验收后才启动下一批。

**目标：** 在保留 Python 分析引擎的前提下，修复数据正确性问题，把 Streamlit 主界面替换为 FastAPI + HTML/CSS/JavaScript 的高质量科研工作台。

**架构：** Python 负责数据采集、归一化、去重、分析、缓存和报告；FastAPI 提供 JSON/任务/报告接口；浏览器端使用原生 HTML/CSS/JavaScript 和本地 ECharts 资源，不依赖 Streamlit 页面结构。

## 视觉方向

**模式：** Operate。用户来这里完成任务，不做营销落地页。

**产品名：** 文脉 / Research Atlas。

**视觉世界：** 现代研究工作台与学术图谱编辑部的结合。信息密度高，但层级清楚；以冷灰绿中性色为底，深墨色文字，青绿色主操作，琥珀色表示增长，珊瑚红表示风险，蓝色表示引用。避免紫蓝渐变、发光玻璃、奶油色营销页和满屏圆角卡片。

**首屏：**

- 左侧窄图标导航
- 顶部产品名、全局检索和系统状态
- 主区域为检索配置 + 当前数据源健康 + 最近查询/演示入口
- 检索后同一工作台进入结果态，显示指标、来源状态和证据标签页

**组件：**

- 统一 Lucide 线性图标
- 8px 以内圆角
- 表格、抽屉、分段控制、开关、滑块和提示采用一致词汇
- 固定尺寸图标按钮、状态标签和指标块，避免动态内容导致布局跳动
- 不使用卡片嵌套卡片

**图表：**

- 趋势：ECharts 折线/面积图，缺失年份断线
- 来源：状态矩阵或横向条形图，失败与空结果使用不同标记
- 关键词：力导向图，只显示高权重节点标签
- 引用：有向图或核心论文关系视图
- 选题：证据卡 + 明示线索强度组成，不显示为统计概率

## 设计参考

用户提供的参考文章：

- <https://blog.csdn.net/qq_52964132/article/details/158284469>

从中采用的研究路径：

- Mobbin / UI Sources：研究真实工作流和空态
- SaaSFrame：研究 B2B 工作台和指标布局
- Refero / Design Vault：研究组件和设计系统
- Awwwards / Codrops：只借鉴节奏和交互表达，不复制品牌

## 技术约束

- Python 3.11+
- FastAPI + Uvicorn
- Jinja2 只用于首次渲染静态外壳，不把业务状态放进模板
- 原生 HTML/CSS/JavaScript
- ECharts 本地 vendored，不在运行时依赖 CDN
- Lucide 图标使用本地 SVG sprite 或本地模块
- 不引入 React/Vue 只为重写而重写
- API 必须可在没有浏览器时通过 TestClient 测试
- 前端必须可在本地演示数据下完整运行

## 目标文件结构

```text
code/
├── web/
│   ├── __init__.py
│   ├── app.py
│   ├── jobs.py
│   ├── schemas.py
│   ├── serializers.py
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── css/app.css
│       ├── js/app.js
│       ├── js/charts.js
│       ├── icons/lucide-sprite.svg
│       └── vendor/echarts.min.js
├── tests/
│   ├── test_web_api.py
│   ├── test_web_jobs.py
│   └── test_web_assets.py
└── ...
```

---

## Batch 13：缓存、来源状态与趋势正确性

**目标：** 修复会导致错误结论或误导界面的 P0/P1 数据问题。

**主要文件：**

- 修改：`code/src/utils/cache.py`
- 修改：四个 Adapter 的缓存调用
- 修改：`code/src/apis/aggregator.py`
- 修改：`code/src/analysis/keywords.py`
- 修改：`code/src/analysis/trends.py`
- 修改：`code/src/processing/normalize.py`
- 修改：`code/src/apis/crossref.py`
- 修改：`code/src/apis/openalex.py`
- 修改：`code/app.py`
- 修改：`code/tests/test_cache.py`
- 修改：`code/tests/test_crossref.py`
- 修改：`code/tests/test_openalex.py`
- 修改：`code/tests/test_keywords.py`
- 修改：`code/tests/test_trends.py`
- 修改：`code/tests/test_app_helpers.py`
- 修改：`doc/BATCH_STATUS.md`

**验收：**

1. 缓存支持 TTL、抓取时间、版本和强制刷新；过期缓存不返回。
2. 空响应不会永久缓存。
3. 成功和空结果来源的错误列必须为空；只有失败来源显示错误。
4. Crossref/OpenAlex 年份 0 和布尔年份被拒绝；关键词规范大小写。
5. 零基期增长词进入 `emerging_keywords`，并保留 rising/stable/declining。
6. 跨年缺口使用年度窗口或 CAGR，明确比较区间。
7. 修复 `BATCH_STATUS.md` 中 Batch 1 与 Batch 12 记录串位。
8. 完整 `pytest` 通过。

---

## Batch 14：Adapter 契约、Pipeline 数据完整性与引用口径

**目标：** 修正数据来源契约和端到端数据结构，让 Web API 可以可信消费。

**主要文件：**

- 修改：`code/src/apis/semantic_scholar.py`
- 修改：`code/src/apis/crossref.py`
- 修改：`code/src/apis/aggregator.py`
- 修改：`code/src/pipeline.py`
- 修改：`code/src/processing/author_align.py`
- 修改：`code/src/models/venue.py`
- 修改：`code/src/analysis/keyword_graph.py`
- 修改：`code/src/analysis/topic_suggestion.py`
- 修改：`code/src/utils/export.py`
- 修改相关测试
- 修改：`doc/BATCH_STATUS.md`

**验收：**

1. Semantic Scholar 主题检索改为相关度检索后再按引用数排序，不再返回与主题无关的泛高被引论文。
2. Semantic Scholar 支持可选服务端 API Key，并明确是否请求 references。
3. Crossref 支持分页，超过单页上限不静默截断。
4. 四个 Adapter 使用一致归一化入口，年份和关键词口径一致。
5. Citation 同时报告记录数和图唯一边数；无法匹配引用有统计。
6. `run_pipeline` 接受逐源状态并保留失败、空结果和分析错误。
7. Author、Venue 进入 PipelineResult 和导出报告。
8. 关键词图复用一次抽取、限制低支持度边，并记录构图规模。
9. 完整 `pytest` 通过。

---

## Batch 15：FastAPI 后端、任务与离线演示

**目标：** 建立不依赖 Streamlit 的稳定 Web API。

**主要文件：**

- 创建：`code/web/__init__.py`
- 创建：`code/web/app.py`
- 创建：`code/web/jobs.py`
- 创建：`code/web/schemas.py`
- 创建：`code/web/serializers.py`
- 创建：`code/tests/test_web_api.py`
- 创建：`code/tests/test_web_jobs.py`
- 修改：`code/requirements.txt`
- 修改：`code/README.md`
- 修改：`doc/BATCH_STATUS.md`

**接口：**

- `GET /api/health`
- `POST /api/search`
- `GET /api/jobs/{job_id}`
- `POST /api/jobs/{job_id}/cancel`
- `GET /api/jobs/{job_id}/result`
- `POST /api/demo`
- `GET /api/jobs/{job_id}/report?format=md|csv`

**验收：**

1. 搜索在后台执行，前端可轮询逐源进度、耗时和状态。
2. 任务可取消等待；底层请求超时受总预算控制。
3. 最近任务结果落盘，服务重启后可按 job id 恢复。
4. 离线 demo 走完整分析、图和导出，并明确标记为演示数据。
5. API 输入校验返回中文、可定位字段的错误。
6. 不泄露 API Key。
7. TestClient 覆盖成功、部分失败、全失败、取消、恢复和报告下载。

---

## Batch 16：Web 工作台与设计系统

**目标：** 完成新的 HTML/CSS/JavaScript 主工作台。

**主要文件：**

- 创建：`code/web/templates/index.html`
- 创建：`code/web/static/css/app.css`
- 创建：`code/web/static/js/app.js`
- 创建：`code/web/static/icons/lucide-sprite.svg`
- 创建：`code/web/static/vendor/echarts.min.js`
- 创建：`code/tests/test_web_assets.py`
- 修改：`code/web/app.py`
- 修改：`code/README.md`
- 创建：`DESIGN.md`
- 修改：`doc/BATCH_STATUS.md`

**首屏验收：**

1. 产品名、检索框、年份、来源和数量在首屏可见，不出现营销大标题。
2. 有最近查询、来源健康、离线演示入口和明确的空态。
3. 视觉为冷灰绿中性底、墨色文字、青绿主色、琥珀增长色、珊瑚风险色和蓝色引用色。
4. Lucide 图标统一；按钮、字段、标签、状态使用同一组件语言。
5. 桌面 1440px 和移动 390px 不重叠、不裁切、不依赖宽表横向滚动。
6. 键盘焦点、对比度、语义标题层级和 `aria-live` 进度提示通过检查。

---

## Batch 17：分析视图、导出与最终验收

**目标：** 完成结果态全部视图并做最终视觉、功能和交付验收。

**主要文件：**

- 创建：`code/web/static/js/charts.js`
- 修改：`code/web/static/js/app.js`
- 修改：`code/web/static/css/app.css`
- 修改：`code/web/app.py`
- 修改：`code/web/jobs.py`
- 修改：`code/src/utils/export.py`
- 修改：`code/tests/test_web_api.py`
- 修改：`code/tests/test_export.py`
- 修改：`code/tests/test_web_assets.py`
- 修改：`README.md`
- 修改：`code/README.md`
- 修改：`doc/PROJECT_STATUS.md`
- 修改：`doc/BATCH_STATUS.md`
- 修改：`DESIGN.md`

**验收：**

1. 概览、趋势、关键词、引用、选题和论文六个视图全部可用。
2. 趋势缺失年份断线；来源失败/空结果与零结果区分。
3. 关键词和引用图有节点详情、过滤和可访问表格替代。
4. 论文详情抽屉显示作者、期刊、摘要、DOI 外链和来源。
5. 报告包含生成时间、查询、缓存状态、来源状态、论文附录和部分分析说明。
6. Markdown/CSV 可下载并重新读取。
7. 真实 API 小样本、部分失败和离线 demo 均实际运行。
8. 桌面/移动截图和浏览器交互证据保存。
9. 完整测试、编译、health、无秘钥、无缓存产物、工作树干净。
10. 最后一次双子 Reviewer 完成，所有 Critical/Important 问题处理完毕。

## 全局验收

每个 Batch 必须：

1. 先读 `AGENT.md`、`code/AGENT.md`、本计划和对应 Batch。
2. 检查 `git status --short --branch`。
3. 先写失败测试，再实现。
4. 运行当前测试和完整 `pytest`。
5. 只在最后开启一次双子 Reviewer。
6. 修复当前 Batch 引入的问题。
7. 更新 `doc/BATCH_STATUS.md`。
8. 提交并保持工作树干净。
9. 不执行 `git push`；由总调度员同步 GitHub。

