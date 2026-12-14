# 文脉 / Research Atlas 设计系统

**适用范围：** `code/frontend/` React 工作台
**界面模式：** Operate。用户进入页面是为了完成检索、观察任务并核查结果，不是浏览营销内容。
**设计基线：** 苹果官网式的克制、留白、清晰层级与柔和状态过渡，同时保留科研工作台需要的信息密度。

## 设计原则

1. 首屏就是工作台。产品名、检索字段、来源选择和当前系统状态必须立即可见。
2. 一个视觉层级只承担一种职责。标题负责定位，细线负责分区，状态色只表达状态。
3. 证据优先于装饰。数字、来源、错误、耗时和 DOI 都应可核查，不用氛围化视觉替代事实。
4. 保持安静。无紫蓝渐变、无玻璃模糊、无装饰性光斑、无营销式超大标题。
5. 交互词汇稳定。按钮、字段、状态、列表和焦点样式在不同状态下保持同一形状与行为。

## 色彩

采用 Restrained 色彩策略：中性面承载信息，青绿只用于主操作和当前选择，其他颜色只承担语义。

| Token | 值 | 用途 |
|---|---|---|
| `canvas` | `#f3f6f4` | 页面冷白灰绿底 |
| `surface` | `#fbfcfb` | 表单、结果面板和主要表面 |
| `surface-strong` | `#f6f8f7` | 控件底、弱分区和悬停底 |
| `line` | `#dbe3de` | 常规细边框 |
| `line-strong` | `#c7d2cb` | 悬停边框和弱分隔 |
| `ink` | `#17221d` | 主文字与数字 |
| `ink-muted` | `#53635b` | 说明文字 |
| `ink-faint` | `#65736c` | 占位、元数据和辅助信息 |
| `accent` | `#0f766e` | 主按钮、焦点、当前导航 |
| `accent-strong` | `#0b5f59` | 主按钮悬停与强调文字 |
| `accent-soft` | `#e7f2ef` | 选中控件和当前导航底 |
| `growth` | `#2e7d5b` | 成功、完成和增长 |
| `warning` | `#a36a12` | 空结果、部分完成和注意 |
| `danger` | `#c24f42` | 失败、超时和风险 |
| `citation` | `#3d6f9f` | 引用、DOI 和演示标识 |

颜色不单独承担含义。所有状态同时包含图标、文字和语义色。

## 字体与数字

- 字体栈：`-apple-system`, `BlinkMacSystemFont`, `"SF Pro Text"`, `"Segoe UI"`, `"PingFang SC"`, `"Hiragino Sans GB"`, `"Microsoft YaHei"`, sans-serif。
- 页面标题：30px 移动端 / 38px 桌面端，字重 600，字距约 `-0.035em`。
- 结果标题：26px 移动端 / 32px 桌面端，字重 600。
- 面板标题：17px，字重 600。
- 正文：14–15px，行高 1.6–1.75。
- 辅助信息：11–12px，行高 1.5。
- 数字统一使用 tabular numerals。统计值、耗时、年份、进度不因数字宽度变化而跳动。

## 布局

### 1440px

- 左侧 72px 图标导航，顶部 64px 产品栏。
- 主内容最大宽度 1520px，左右 32px 安全边距。
- 工作区在 1360px 及以上为 `minmax(0, 1fr) + 310px` 两列；右侧放来源健康、离线演示和最近查询。
- 检索表单保持单层表面；数据源选项是表单控件，不构成嵌套卡片。
- 结果态主列继续保留核心论文与分析导航，右列保留来源证据。

### 1280px 与 1160px

- 工作区改为单列，来源健康、演示和最近查询移到主内容下方，避免 310px 侧栏挤压结果 Tab。
- 结果头部标题与操作区分行；新建、分享、重试保持紧凑按钮行，导出按钮单独一行。
- 六视图 Tab 保持单行等宽，长标题和按钮组不互相挤压。

### 1024px 与 768px

- 768px 以下左侧图标栏收起，使用顶部六列移动导航。
- 检索表单铺满内容宽度；年份和来源控件保持两列。
- 右侧来源健康、演示和最近查询移动到主内容下方。
- 页面本身不出现横向滚动；仅结果视图 Tab 在窄于内容宽度时允许容器内横向滚动。

### 390px

- 顶部导航保持六列，所有图标和中文标签在单屏宽度内。
- 表单、来源选项、按钮和结果列表改为单列。
- 论文题名、作者、期刊、错误和 DOI 允许换行；长任务编号使用 `break-all`。
- 结果视图 Tab 保持单行，以 84px 最小宽度在容器内横向滚动，不换行、不裁成两排。
- 统计指标在移动端纵向排列，不使用宽表或页面级横向滚动。

## 组件

### 主按钮

- 青绿实底、白字、7px 圆角、最小高度 40px。
- 悬停加深，按下位移 1px；禁用时移除位移并降低对比度。
- 图标使用 `lucide-react`，线宽统一在 1.8–2。

### 次按钮与图标按钮

- 次按钮使用细边框和表面色，避免与主操作争夺注意力。
- 图标按钮固定 40–44px 点击区域；未知含义的图标必须有 `aria-label` 和 `title`。

### 输入与校验

- 输入高度 44px，边框 1px，圆角 7px。
- 默认、悬停、焦点、禁用、错误五种状态完整。
- 错误信息紧邻字段，并同时提供 `aria-invalid` 和 `aria-describedby`。
- 提交后焦点移动到第一个错误字段。

### 来源选择

- 使用原生 checkbox 承载可访问状态，视觉层使用统一勾选标记。
- 选中态使用 `accent-soft` 底和青绿边框；未选中态保持表面色。
- 来源说明在移动端可换行，不使用固定宽表。

### 状态标签

- 圆角 6px，不使用大胶囊。
- 成功为灰绿，空结果为琥珀，失败为珊瑚，引用和演示为蓝色。
- 标签必须带文字，不允许只用颜色点表达成功或失败。

### 进度与骨架

- 整体进度条高 6px，宽度 500ms 缓出过渡。
- `role="progressbar"` 提供当前值和当前阶段的可读文本。
- 任务等待或结果加载使用低对比骨架，不使用居中转圈作为唯一反馈。
- `aria-live="polite"` 通知阶段变化；错误面板使用 `role="alert"`。

### 核心论文

- 使用语义有序列表，不使用需要横向滚动的宽表。
- 排序依据是当前结果集内的被引次数，需在标题说明中明确。
- 每项保留题名、期刊、年份、来源、DOI、被引次数和紧凑的元数据完整度标记。
- 作者字段为空时不渲染作者行，不使用“作者信息待补充”等重复占位；题名、期刊、年份和来源仍独立可核查。
- 移动端元数据和来源标签自然换行。
- 首屏默认显示 6 篇，提供“查看更多 6 篇”和“查看全部论文”；页脚明确显示“当前显示 X / 共 Y 条”。

### 论文筛选与排行

- 论文清单提供年份、来源、最低被引、元数据完整度和排序方式五个控件；控件最小高度为 40px。
- 排序支持引用数从高到低、年份从新到旧、完整度优先、题名顺序和“与当前方向相关度”；所有并列项使用题名和 paper_id 稳定排序。
- 方向相关度只在存在 direction scope 时可用；无方向范围时选项禁用，并显示“从方向卡片筛选到论文后可用”。
- 方向相关度公式固定为：关键词重叠 30% + 题名/摘要命中 15% + 关键词图邻接 15% + 引用支持 15% + 年份新近度 10% + 元数据完整度 15%。分数为 0–1 相对相关度，不显示为概率。
- 每篇方向范围内论文显示匹配关键词、匹配理由和两位小数相对分数；重复 DOI 或 paper_id 只保留元数据、引用和年份更优的一条。
- 作者与期刊排行只读取当前结果中后端返回的 `authors` / `venues`，并与当前返回论文的 `paper_ids` 取交集；空名称和没有可见论文的实体不会进入排行。
- 排行默认显示前 5 项，点击作者或期刊进入该实体对应的论文筛选范围，再次点击或使用“清除范围”恢复。
- 筛选区在 390px 下改为单列，所有标签和排行名称允许换行，不使用内部横向滚动或固定最小宽度。

### 结果密度与方向待办

- 论文清单默认显示 20 条，提供“加载更多 20 条”和每页 20/50/100 选择；关键词表默认显示 30 条；引用关系表默认显示 12 条；核心论文默认显示 6 条。
- 所有受控列表使用共享 `useVisibleItems` 与 `PaginationFooter`，始终显示“当前显示 X / 共 Y”，不得静默截断。
- 方向卡片提供“加入待办/已加入”切换；待办以 `jobId + directionId` 去重，保存类型、标题、关键词、代表论文、论文范围、加入时间、来源查询和阅读状态。
- 待办持久化使用 `{ version: 2, todos: [...] }` 信封；旧 `v1` 数组自动迁移，损坏或非法结构回退为空列表并显示中文提示，不能白屏。
- 待办状态固定为“待读 / 在读 / 已完成”；面板支持关键词搜索、按加入时间/状态排序和 Markdown 导出。
- “待办”入口同时出现在桌面侧栏和顶部操作区，面板在桌面为右侧抽屉、移动端为底部面板；支持单条删除后 5 秒撤销，清空必须在面板内二次确认。
- 打开面板时校验唯一 job 的结果是否仍可用；job 不存在或结果已过期时显示“原分析已失效”，禁用原分析和论文范围入口，只保留复制关键词。网络校验失败显示可重试的中文提示，不清空列表。
- 待办只写入浏览器 `localStorage`，刷新后恢复；不依赖账号，不发送待办内容到服务端。
- 面板列表使用方向键切换事项，Enter 激活当前事项；空态提供“前往方向页”，无搜索结果提供“清除搜索”。
- 待办面板使用 `role="dialog"`、Escape 关闭、焦点循环、背景 `inert`、背景滚动锁和关闭后焦点恢复；移动端底部面板处理安全区，390px 面板宽度与页面滚动宽度不得溢出。

### 结果视图导航

- 结果态使用 `概览 / 趋势 / 关键词 / 引用 / 选题 / 论文` 六个稳定视图。
- 导航同时出现在桌面图标栏、移动端六列导航和结果页 Tab 栏；当前视图只使用青绿浅底，不使用额外装饰。
- Tab 使用 `role="tablist"`、方向键、Home/End 和单一 Tab 停靠点；视图面板通过 `aria-controls` 与 `aria-labelledby` 关联。
- 结果页六 Tab 始终同一水平行，每个按钮至少 84×40px；空间不足时只滚动 Tab 容器，不产生页面横向溢出。
- 视图切换不改变检索结果、来源状态或最近查询。

### 来源健康

- 来源名称与错误说明允许换行，不使用省略号裁切。
- 列表使用容器查询；容器窄于 360px 时状态标签折到下一行并与来源图标对齐。
- 中等宽度页面先切换工作区为单列，再让来源健康横向展开，避免在 310px 侧栏中挤压。
- `rate_limited` 来源徽标显示“上游限流”，不能继续显示笼统“失败”；说明同时保留“稍后可重试”。
- 来源健康底部只显示 OpenAlex mailto 是否配置；只读取布尔状态，不显示邮箱。
- OpenAlex 未配置时提示服务端 `OPENALEX_MAILTO`。
- 历史任务中的 `semantic_scholar` 只显示为“已停用来源（历史记录）”，说明“仅保留历史记录，不再请求或重试”，不显示旧 429 或重试入口。

### 图表系统

- Recharts 只承担趋势面积图、关键词散点图和来源健康横向条形图；关键词/引用网络使用确定性轻量 SVG。
- 图表颜色来自 `charts/chartTokens.ts`，与页面语义色一致。成功、空结果、失败必须同时有文字标签，颜色不能单独承担含义。
- 趋势图从查询起始年到结束年生成完整年份轴；缺失年份使用 `null` 与 `connectNulls={false}` 断线，不按 0 补齐。
- 趋势图使用青绿到透明的面积渐变、虚线网格、可见轴线和最新观测标记；Tooltip 统一显示年份与“篇”单位。
- 来源健康条形图保留所有来源行。保留数按 `success/empty/failed` 状态着色，质量过滤数固定使用琥珀色；图例同时解释成功、空结果、失败和过滤，零结果使用最小可见基线。
- 关键词气泡图按 `emerging/rising/stable/declining/insufficient` 分组着色，颜色与关键词网络节点完全一致，不使用单一绿色。
- 每个网络图都提供可选节点、键盘焦点、节点详情和表格替代；移动端表格替代改为逐条列表。
- 关键词网络最多展示 16 个节点和 24 条边，引用网络最多展示 16 个节点和 36 条边；超出上限时按权重降序保留，并在图例显示“可见边 / 候选边”。
- 网络布局使用固定 seed、固定初始位置和固定 tick 数后停止的 `d3-force`，不使用持续抖动或随机布局。
- 关键词节点颜色承载趋势语义：新兴为蓝、上升为琥珀、稳定为青绿、下降为珊瑚、数据不足为中性灰；节点面积按中心性/连接度映射，默认第一屏不隐藏语义图例。
- 引用图使用“引用方 → 被引方”的有向曲线，箭头停在目标节点外缘；自环保留为环形箭头，引用方、被引核心与均衡节点使用不同角色色。
- 悬停或选择节点时突出该节点与一跳邻居，其他节点和边降低对比度。选择状态设置 `aria-pressed`，焦点状态与悬停状态使用相同邻域规则。
- 标签按节点四周候选位置避让，超过长度后截断并提供完整 `aria-label`；移动端切换到更窄、更高的专用布局，提升字号并隐藏次要标签，避免整体缩放后不可读。
- `prefers-reduced-motion` 同时关闭网络节点过渡和页面非必要动画；所有 Recharts 动画关闭。
- Recharts 视图按需加载，避免把图表运行时全部放入首屏主包。

### 论文详情

- 核心论文和论文清单均可打开详情抽屉。
- 抽屉显示作者、期刊、年份、来源、摘要、DOI 外链和被引次数；桌面从右侧展开，移动端从底部展开并处理安全区。
- 抽屉顶部展示作者、摘要、DOI、期刊/会议、年份五项元数据完整度，并同时给出“已收录/缺失”文字。
- 空作者只在作者字段显示一次“作者字段未收录”，完整度列表不重复这句提示。
- 打开后焦点进入关闭按钮，Tab 在抽屉内循环，Escape 关闭，关闭后焦点回到触发论文。
- 打开期间主应用根节点设置 `inert`，避免键盘和辅助技术继续访问背景内容。

### 导出

- 结果页提供 Markdown 与 CSV 按钮，下载请求经过统一 API 客户端，能够显示 409、网络错误和后端错误。
- 部分完成结果仍允许导出；报告保留成功、空结果、失败来源，并明确标注“分析完整性：部分”。
- 报告包含生成时间、查询、缓存口径、来源覆盖、分析状态、选题线索和论文附录。

### 论文批量选择与 BibTeX

- 论文行左侧使用独立原生 checkbox，整块 40px 标签区域作为触控目标；勾选不得触发详情抽屉。
- 论文工具条提供“本页可见”全选/取消、“已选择 N 篇”和“清空选择”。部分选择时全选框为 indeterminate。
- “导出 BibTeX”在没有选择时禁用，`aria-describedby` 连接中文说明；选择与当前 `job_id` 绑定，切换任务或重新检索立即失效。
- citekey 使用可读前缀加稳定身份哈希，只接受 ASCII 字母、数字、下划线和连字符；同一批导出内再次去重。
- BibTeX 只输出真实存在的作者、题名、年份、venue、DOI 与 arXiv 字段，不生成 volume、number、pages、publisher 占位。
- 所有字段折叠控制字符并转义 TeX 特殊字符；闭合花括号、换行和 `@` 文本不能构成额外 entry。

### GB/T 7714 单篇复制

- 论文详情提供“复制引用”，不要求用户手工选择文本。
- 单篇复制固定使用 `[1]`，界面同时说明“当前顺序编码序号，不影响正文编号”。
- 期刊、会议、预印本、DOI-only 和缺失 venue 使用 `[J]`、`[C]`、`[EB/OL]`、`[J/OL]`、`[Z]` 降级；缺少卷期页或出版社时省略。
- Clipboard API 失败或不可用时回退到临时 textarea + `execCommand("copy")`；成功和失败均写入中文 `aria-live` 状态，不抢焦点。

### 移动端加载与刷新

- 768px 以下论文列表使用 `IntersectionObserver` 触底加载；首页仍显示共享“当前显示 X / 共 Y”，不另建状态库。
- 浏览器不支持 observer 时回退为原有“加载更多”按钮；桌面始终保留按钮和 20/50/100 页大小控制。
- 下拉刷新仅在粗指针/触摸设备、页面滚动位于顶部且单指纵向下拉时启动；阈值 64px，使用阻尼距离和 48px 状态条反馈。
- 状态条通过 `aria-live="polite"` 报读“下拉刷新 / 松开刷新 / 正在刷新 / 已刷新 / 刷新失败”，不移动焦点。
- 刷新失败必须保留当前论文、筛选和滚动内容；刷新请求进行中锁住第二次触发。刷新只读取当前 job 已保存结果，不伪装成重新检索。
- 390px 下选择控件、导出按钮和加载控件不小于 40px；详情抽屉、方向待办与页面级横向滚动不得互相冲突。

### 移动端自检

- 工作台顶部提供固定 `/mobile` 图标入口，自检页顶部只保留返回工作台与当前服务状态，不重复六视图导航。
- 自检页使用单层双列面板：桌面分四区，移动端单列；服务值、viewport 和 DPR 使用稳定右列，长值可换行，不允许拆成不可读的单字列。
- 服务身份显示 `service`、`runtime`、`version`；三源以 `true/false + 可用/不可用 + 图标` 同时表达，不使用颜色作为唯一含义。
- 时间差标注 `HTTP Date header（秒级）`；header 缺失时显示不可用，不展示邮箱、API Key、完整环境或推测时间。
- 触控目标结果必须来自当前 DOM 的实测尺寸，显示目标数、最小宽高与失败项；`data-mobile-touch-target` 至少覆盖返回、重试和重新测量入口。
- 健康或能力失败时对应区域使用 `role="alert"` 和重试按钮，设备环境继续可见；页面底部使用 `env(safe-area-inset-bottom)`。
- 390×844 页面 `scrollWidth` 必须等于 viewport；可见按钮和链接宽高均不小于 40px。

## 状态设计

| 状态 | 主要反馈 | 恢复路径 |
|---|---|---|
| 初始空态 | 检索配置、来源等待、最近查询空态 | 填写主题并提交，或打开离线演示 |
| 创建中 | 主按钮 loading，字段临时禁用 | 等待任务创建 |
| 排队/运行 | 整体进度、逐源状态、耗时、取消按钮 | 取消或等待完成 |
| 成功 | 指标、来源健康、核心论文、分析导航 | 新建检索 |
| 部分来源完成 | 琥珀提示“部分来源完成”，成功来源仍生成结果 | 查看逐源错误后重试失败来源 |
| 上游限流 | 明确“上游限流，稍后可重试”，保留可用结果 | 稍后重试失败来源 |
| 全部来源限流 | 终态错误标题为“上游限流”，不显示“检索失败” | 配置凭据、检查代理出口、稍后重新检索 |
| 全失败 | 珊瑚错误面板与恢复说明 | 调整条件或检查网络 |
| 超时 | 明确预算和来源超时状态 | 减少来源或返回上限 |
| 取消 | 停止等待并保留检索条件 | 修改条件后重新提交 |
| 离线演示 | 蓝色演示标签与本地 fixture 说明 | 新建在线检索 |
| 网络受限 | 结构化 `network_restricted`，说明普通 PowerShell 与离线 demo | 运行 `code\start.ps1` 或使用离线演示 |

## 动效

- 大多数状态过渡为 150–220ms ease-out。
- 只动画状态变化：按钮反馈、焦点、进度条宽度、骨架呼吸。
- 不做页面入场编排，不做装饰性漂浮、发光或连续背景动画。
- 尊重 `prefers-reduced-motion`，关闭平滑滚动和非必要动画。

## 可访问性

- 页面提供跳转到主内容的 skip link。
- 每页只有一个 H1，面板使用 H2，论文标题使用 H3。
- 所有字段有可见 label；所有错误与字段关联。
- 键盘焦点统一为 2px 青绿焦点环，偏移 2px。
- 状态、进度和错误都有文本反馈，并配置 `aria-live`。
- 点击目标不小于 40px；移动导航项不小于 44px。
- 正文、占位和辅助文字按 WCAG AA 对比度选择。
- 页面不依赖横向滚动，不通过裁切隐藏溢出内容；唯一例外是结果 Tab 容器自身的可访问横向滚动。

## Batch 18 实现状态

1. `AnalysisViewId` 覆盖 `overview`、`trends`、`keywords`、`citations`、`topics`、`papers`。
2. Recharts 3.11 已接入趋势、关键词和来源健康图；其余网络保持轻量 SVG。
3. `SearchResult` 已类型化引用记录、作者、期刊、趋势窗口、图节点/边和选题强度组成。
4. 核心论文、完整论文清单和详情抽屉共享同一论文格式与 DOI 规则。
5. Vite 输出继续固定到 `code/web/static/dist`，FastAPI SPA fallback 路由契约不变。
6. 桌面 1440×900 和手机 390×844 的检索、六视图与概览已实际检查；平板 768×1024 的检索与概览已检查。
7. 所有主要按钮、筛选控件和导航交互目标提升到至少 40px；移动导航保持 44px。
8. 关键词和引用表格在 1024px 以下改为逐条列表，避免平板横向滚动。
9. 抽屉增加底部安全区、背景 `inert`、焦点循环和关闭后焦点恢复。
10. 受限网络不再显示底层 WinError 堆栈；错误面板展示结构化恢复步骤，逐源状态使用 `error_code`。

## Batch 20 实现状态

1. 安装并固定 `d3-force@3.0.1` 与 `@types/d3-force@3.0.10`，网络布局与筛选拆为 `networkLayout.ts`、`networkSelection.ts`、`NetworkNodes.tsx`、`NetworkEdges.tsx`、`NetworkLegend.tsx`。
2. 关键词网络默认 16 节点、最多 24 条高权重边；引用网络默认 16 节点、最多 36 条高权重有向边。强制刷新或切换节点上限不会改变后端图数据。
3. 布局对同一节点/边输入输出同一组坐标：固定随机源、固定初始位置、关键词 170 tick、引用 190 tick，完成后显式停止。
4. 引用边从引用节点指向被引节点，箭头不再被目标节点覆盖；自环使用独立曲线路径并计入边上限。
5. 邻接高亮、内部标签避让和移动端专用画布均由纯函数/独立组件实现；桌面与 390px 实测可见标签零重叠。
6. 引用空态和 `reference_not_in_result_set`、`reference_identifier_missing`、`ambiguous_reference` 均显示中文标题、解释与恢复建议，同时保留技术代码便于诊断。
7. 所有 TSX 文件保持低于 350 行；`KeywordsView`、`CitationsView` 的详情、指标、表格和诊断均已拆分。
8. 1440×900 与 390×844 的离线 demo 关键词、引用视图已实际截图；移动端 `scrollWidth == clientWidth`，引用边箭头属性完整。

## Batch 21 实现状态

1. `formatAuthors` 返回 `string | null`，作者为空或只含空白时不再输出占位；核心论文、论文清单和选题代表论文只在有上下文时渲染作者/期刊/年份行。
2. `paperMetadataMissingFields` 使用 Batch 19 的 `metadata_completeness` 并复核当前字段值，列表显示“元数据完整”或“元数据部分缺失 N”。
3. 论文清单增加年份、来源、最低被引、完整度和稳定排序；筛选控件、排行入口和重置操作为 40px，390px 单列显示。
4. 作者与期刊排行只聚合当前结果返回实体和当前论文 ID，空名称、空结果实体及不在当前论文集合中的实体均被排除。
5. 论文详情增加五项完整度清单，DOI 与来源继续可核查；空作者提示在抽屉内只出现一次。
6. `filterAndSortPapers`、`paperCitationContext`、`buildAuthorRankings` 和 `buildVenueRankings` 为纯函数，筛选、搜索和排序可使用空作者数据。
7. 前端契约从 15 项增加到 22 项；1440×900 与 390×844 的离线 demo 论文视图已实际截图，移动端 `scrollWidth == clientWidth`。

## Batch 22 实现状态

1. 部分来源失败时显示“重试失败来源”；后端只请求父任务失败来源，并复用已成功论文、引用和来源快照。
2. 父任务未结束或无失败来源时返回 409 `parent_not_terminal` / `retry_unavailable`。
3. `job` 与 `view` 查询参数恢复任务和当前分析视图，URL 状态优先于 localStorage。
4. 趋势、来源、关键词、引用和选题提供当前可见数据 CSV；低质量记录通过高级设置显式开启，默认关闭。

## Batch 23 实现状态

1. `lib/analysisViewIds.ts` 成为六类视图 ID 顺序、类型和 URL 守卫的唯一来源；`viewRegistry.tsx` 使用 `Record` 保证六类视图元数据完整。
2. `lib/jobState.ts` 统一活跃、结果、终态失败和失败来源判断；`lib/workspaceErrors.ts` 统一 API 异常、网络受限、取消和超时恢复文案。
3. 已删除的原 `lib/paper.ts` 拆为 `paperMetadata.ts`（作者/DOI/来源/完整度）和 `paperCollection.ts`（搜索/筛选/排序/排行），无重复兼容聚合层。
4. 网络布局拆为 `networkGeometry.ts`、`networkLabelLayout.ts` 和 `networkLayout.ts`；固定 tick、稳定布局和标签避让契约不变。
5. `SourceFetchResult`、重试快照、结果 JSON 和前端 `ResultSource` 统一包含 `error_code`。
6. 浏览器验收使用注入假 fetcher 的 FastAPI 服务，覆盖部分失败、手工重试、成功合并、409、分享恢复、CSV 和低质量开关。
7. 1440×900、768×1024、390×844 对检索、六类视图、详情抽屉、部分失败和高级设置执行全页滚动 DOM 扫描；无横向溢出、可见交互重叠、文字裁切或小于 40px 的当前视口触控目标。
8. 前端契约 32 项、后端 585 项；截图与机器可读验收报告保存到 Batch 23 可视化目录。

## Batch 24 实现状态

1. 作者疑似链接按规范姓名、token、姓氏和首字母候选桶比较；2,000/5,000 作者实测约 0.022/0.059 秒，并支持协作式 deadline/cancel。
2. 质量门只在题名标记且缺少作者、摘要、关键词、引用等研究证据时过滤；`placeholder_title` 作为独立质量标记。
3. 统计口径统一为抓取、质量保留、去重贡献三阶段；任务、结果、概览与 CSV 使用同一字段语义。
4. 公开结果只引用当前返回的论文集合；citations、authors、venues、keywords 和 graphs 都有独立上限与完整 totals。
5. 无机构的同名或疑似作者在排行中聚合为“身份待核验”组，并显示已知机构。
6. 四源共享绝对截止时间；分页、重试、退避和请求前统一检查，超时或取消后不再发起新请求。
7. 轮询、结果加载、分享恢复和下载失败使用各自 retry；恢复完成前不临时删除 `job/view` URL 状态。
8. 前后端 CSV 对公式起始字符做安全处理；390px 网络 `role="button"` 节点透明命中框实测不小于 52.62×48.57px。
9. 开启低质量记录时，论文列表和详情显示中文 `quality_flags`。
10. FastAPI 与 Vite 两个入口各完成 46 项浏览器检查、40 次截图断言（38 个唯一 PNG）。

## Batch 26 实现状态

1. FastAPI 8000 同时服务 React 构建产物与 `/api`；根路径、SPA 深链和静态资源均返回 200，未知 API 保持 JSON 404。
2. `start.ps1` 默认构建并运行单端口生产模式；按源文件时间自动重建过期产物，健康检查通过后只输出 `http://127.0.0.1:8000`。
3. Vite 5173 仅在 `-Dev` 显式启用，输出明确标注“开发模式（非最终入口）”。
4. 工作区双列断点提升到 1360px；1280px 与 1160px 使用单列，来源健康不再受 310px 侧栏挤压。
5. 结果六 Tab 改为固定单行，窄屏在 Tab 容器内横向滚动；键盘方向键、Home/End 和单一 Tab 停靠点保持不变。
6. 来源健康使用 `container-type` 与 360px 容器断点，名称、计数、错误与状态允许换行。
7. 部分结果标题统一为“部分来源完成”；`rate_limited` 显示“上游限流，稍后可重试”；“检索失败”仅用于无可用结果的终态失败。
8. 1024×768、1160×800、1280×800、1440×900、768×1024、390×844 完成 36 个“视口 × 视图”布局检查，1160 与 1024 截图非空。

## Batch 27 实现状态

1. OpenAlex 每个请求带稳定 `Wenmai-Research-Atlas/0.28` User-Agent；服务端配置 `OPENALEX_MAILTO` 时附加 `mailto` 参数。
2. `/api/capabilities` 只返回 `openalex_mailto_configured` 与 `semantic_scholar_key_configured` 布尔值；任务错误脱敏同时覆盖邮箱和 Key。
3. S2 继续支持 `S2_API_KEY`；匿名模式推荐每源 20 条，429 优先 `Retry-After`，否则使用抖动退避并自动重试一次。
4. `PipelineRunner` 默认按 250ms 错峰启动四源；启动时间受绝对 deadline 约束，四源最多增加约 0.75 秒调度开销。
5. 适配器层最终 429 也写入 `error_code=rate_limited`；部分成功保持 `partial`，全部来源限流时任务级错误仍为 `rate_limited`。
6. 来源健康以“上游限流”徽标替代“失败”，并紧凑显示 OpenAlex mailto 与 S2 Key 配置状态；部分失败继续提供“重试失败来源”。
7. 正式 8000 浏览器真实检索 `software testing`，每源 5 条：Crossref、OpenAlex、arXiv 成功，S2 429，任务 `partial`、14 篇去重论文。
8. 网络根因已区分：系统代理路径的 OpenAlex 返回 `429 Retry-After=40902`，`NO_PROXY` 直连后返回 200；S2 两条路径均 429 且无 `Retry-After`。

## Batch 28 实现状态

1. 选题页升级为“方向发现”，固定呈现 `新兴方向 / 交叉方向 / 基础方向` 三组；无某类证据时显示该类数据不足原因，不伪造卡片。
2. 方向推荐由趋势增长、关键词图中心性、共现支持、论文被引/引用边和代表论文共同生成；每张卡片包含稳定 `direction_id`、关键词、线索强度、证据、原因、代表论文、相关论文和数据边界。
3. 相关论文按方向关键词重叠、关键词图邻接、引用支持、年份新近度和元数据完整度稳定排序；排除代表论文、重复 `paper_id` 和重复 DOI，并为每篇显示匹配原因与 DOI。
4. “筛选到论文”把代表论文和相关论文合并为方向范围，切换到论文视图后显示关键词、方向名称和“清除方向范围”；论文搜索、筛选和排序继续在该范围内工作。
5. 1440px 三列方向分组、1024/1160px 与 390px 单列堆叠均保持页面无横向溢出；证据展开后长标题、原因、DOI 和匹配理由允许换行。
6. 空趋势、空图、空引用图和低质量过滤后的空论文集合均返回解释，不崩溃；方向与相关论文不包含 `raw` API 响应、邮箱或 Key。
7. 所有方向仅为当前样本上的启发式阅读线索，不声称自动发现研究空白。API / 前端版本更新为 `batch-28` / `0.28.0`。

## Batch 29 实现状态

1. 活动来源收敛为 Crossref、OpenAlex、arXiv；搜索表单显示“已选 3/3”，Semantic Scholar 适配器、专属测试和引用元数据成本开关已删除。
2. `/api/capabilities` 只返回 `openalex_mailto_configured` 和三个实际注册来源；OpenAlex 稳定 User-Agent 与可选 mailto 礼貌池保留。
3. 旧任务或旧结果中的 `semantic_scholar` 通过 `retired=true` 兼容展示，状态统一为“已停用来源（历史记录）”，不会进入新检索、状态图表或失败来源重试。
4. 聚合器、PipelineRunner、默认 demo、来源选择器、来源健康、CSV/报告和错误恢复只使用三源。
5. 正式 8000 真实检索 `software testing`（2021–2026，每源 5 条）三源全部成功，15 条记录去重为 14 篇；页面不再出现 Semantic Scholar 行或对应 429。
6. 六档视口 × 六视图通过，来源健康固定三行；390px 页面无横向溢出。API / 前端版本更新为 `batch-29` / `0.29.0`。

## Batch 30 实现状态

1. 正式健康身份必须同时满足 `service=wenmai-api`、存在且严格等于 `production` 的 `runtime`、以及当前精确版本；缺少运行时、验收运行时和版本不匹配均拒绝复用。
2. 失败来源重试完成后，来源健康与来源 CSV 切换到合并后的 `result.sources`，显示父任务成功来源与本次恢复来源，并明确“本次仅重试 X；其余来源沿用重试前结果”。
3. 公开结果只返回前 500 篇时，venue 的 `paper_count` 和 `average_citation_count` 都从当前公开 `paper_ids` 重算；501 篇边界有回归测试。
4. 代表论文全部落在公开窗口外的方向卡片会被移除，方向数量与 readiness 文案按公开窗口重新生成；旧结果恢复时执行同一规则。
5. 方向证据中的“代表论文间引用边”要求引用边两个端点都属于代表论文集合，不再把单端点相邻边混入该指标。
6. 单个来源触发绝对 deadline 时只把该来源标为 `timed_out`，已成功来源继续分析并形成 `partial` 结果；截止时间后的重试和分页仍不会继续发起新请求。
7. 缺失 `/assets/*` 或已知静态扩展名返回 JSON 404，不再回退成 200 HTML；SPA 深链仍返回 `index.html`。
8. 失败来源重试快照去掉 `raw` 和 `source_records`，保留作者、关键词、摘要、来源、引用计数和分析所需标识，避免完整上游响应造成磁盘膨胀。
9. 版本更新为 `batch-30` / `0.30.0`；正式 8000 继续只保留三源 Uvicorn 服务。

## Batch 32 最终审查修复

1. 持久化结果恢复时，`limits` 保留 papers、keywords、citations、authors、venues 和两类图节点/边窗口；作者、期刊、关键词在论文交集过滤后再次截断，旧任务不能绕过公开上限。
2. 结果头部与来源健康使用同一来源解析：结果 `sources` 非空时优先使用合并结果，空数组时回退任务来源；重试子任务只含失败来源也不会把父任务成功来源计成 0。
3. `direction` 与 job 绑定；无 job 或 job 变化时清除 direction，结果页只接受 URL job 与当前结果 job 一致的论文范围。
4. 方向卡片根节点使用稳定 ID，hash/hashchange 命中自动展开 details；待办抽屉中的导航链接先关闭抽屉，避免同文档导航后 `#root` 保持 inert。
5. 引用表候选边差使用结果引用图真实边数；`.gitkeep` 由 Git HEAD blob 精确恢复，构建后不产生占位文件脏状态。
6. 版本更新为 `batch-32` / `0.32.0`；活动来源仍固定为 Crossref、OpenAlex、arXiv，5173/8043 不进入正式交付链路。

## A2 方向待办实现状态

1. `lib/directionTodos.ts` 升级为 schema v2 信封；读取 `wenmai.direction-todos.v2`，自动迁移 `wenmai.direction-todos.v1` 数组并保留事项，迁移后清理旧键。损坏 JSON、未知版本、错误结构或非法事项整体回退为空列表并返回中文提示。
2. 待办状态为 `unread / reading / completed`，界面显示“待读 / 在读 / 已完成”；状态切换立即持久化，v1 事项迁移时默认“待读”。
3. 面板增加标题/主题/关键词/代表论文搜索、加入时间/状态稳定排序、当前显示/总数和 Markdown 导出。状态排序顺序固定为待读、在读、已完成，同状态内按加入时间倒序。
4. 单条移除立即持久化并显示 5 秒撤销栏；清空使用面板内二次确认。失效 job 和缺失结果按“原分析已失效”处理，隐藏 DOI、原分析和论文范围入口；网络错误按“暂时无法校验”处理并提供重新校验。
5. 待办项可用方向键循环移动焦点，Enter 对有效事项打开论文范围、对失效事项复制关键词；空态“前往方向页”在当前结果存在时切换到选题视图，无结果时返回检索区。
6. 桌面抽屉与移动底部面板均锁定背景滚动并设置 `#root` inert；移动面板包含安全区底部内边距。关闭后优先恢复仍可见的原触发元素，原元素被视口切换隐藏时回退到当前可见待办入口。
7. A2 前端契约从 69 项增加到 79 项；专项 Playwright 验收覆盖打开、搜索、状态、排序、键盘、删除撤销、Markdown、刷新、离线回退、失效卡、清空、空态跳转、390×844 布局和焦点恢复。正式 8000 既有 36 项矩阵继续通过。

## Batch 31 实现状态

1. 新增共享 `lib/pagination.ts`、`hooks/useVisibleItems.ts` 和 `ui/PaginationFooter.tsx`；论文默认 20 条并支持 20/50/100，关键词默认 30 条，引用表默认 12 条，核心论文默认 6 条，均显示当前显示/总数和加载更多。
2. 方向卡片支持加入待办或取消已加入；`lib/directionTodos.ts` 以 `jobId + directionId` 去重并持久化到 `localStorage`，保存方向类型、关键词、代表论文、论文范围、来源查询和加入时间。
3. 顶部操作区和桌面侧栏新增“待办”入口；右侧/底部面板支持移除、清空、打开原分析、跳转论文范围、刷新恢复、Escape、焦点循环和背景 `inert`。
4. 方向卡片“筛选到论文”继续保留关键词与论文范围，并把 `direction` 写入 URL；刷新后可从结果中的 `direction_recommendations` 重建 scope。
5. 新增 `lib/directionRelevance.ts`，公式为 `0.30 keyword + 0.15 title/abstract + 0.15 graph adjacency + 0.15 citation + 0.10 recency + 0.15 metadata`；删除重复 DOI/paper_id 后按分数、关键词命中、邻接、引用、年份、完整度和题名/ID 稳定排序。
6. 论文页在方向范围内默认选择“与当前方向相关度”，每篇显示相对分数、匹配关键词和中文理由；无方向范围时禁用并解释。
7. 1440/1160/1024/768/390 五档视口六视图布局通过；390px 待办面板 `0–390px`、页面 `scrollWidth=390`，桌面与移动截图非空。
8. 正式 8000 三源真实样本：`software testing`，2021–2026，每源 20 条；三源各成功 20 条，去重 48 篇，论文首屏 20/48、关键词 30/200、核心论文 6/48，方向 6 个、相关论文 30 条。
9. 版本更新为 `batch-31` / `0.31.0`；保留正式 8000 单端口，不启动 5173/8043。

## A4 引用导出与移动端工作流实现状态

1. `PaperResultsList` 管理当前 job 的选择状态，提供单篇、本页可见、清空和导出；`paperSelection.ts` 的纯函数保证 job 不匹配时返回空选择。
2. `bibtex.ts` 使用 DOI、arXiv ID 或作者/年份/题名生成可读前缀，附加 FNV-1a 身份哈希；字段级转义覆盖换行、花括号和常用 TeX 特殊字符。
3. 后端统一 Paper 增加 `arxiv_id`，归一化从真实 arXiv ID/外部标识提取，去重合并、重试快照和公开序列化保留该字段；旧记录缺失时为 `null`。
4. `gbtCitation.ts` 生成 `[1]` 单篇顺序编码引用；`CopyCitationButton` 使用 `clipboard.ts` 的 Clipboard API + textarea 双路径。
5. `useVisibleItems` 扩展 observer 模式；`PaginationFooter` 仅在移动 observer 可用时隐藏手动按钮，其余环境保留原按钮。
6. `PullToRefresh` 使用原生非 passive `touchmove`、64px 阈值、重复请求 ref 锁和 48px 状态条；损坏刷新载荷不会覆盖旧 result。
7. A4 专项在 1440×900 与 390×844 通过，移动 20→29 篇、无 observer 手动 20→29、失败刷新保留 29 篇、重复请求被阻止；console error 0。
8. 既有 60 项六档视口矩阵重跑通过，59 张截图，页面横向溢出、小于 40px 控件和控制台错误均为 0。

## A6 手机入口与移动端自检实现状态

1. `start.ps1` 新增显式 `-Lan`：默认仍监听 `127.0.0.1`，`-Lan` 才监听 `0.0.0.0`；`-Dev` 与 `-Lan` 的组合被拒绝。
2. 内网 IP 优先从带默认网关的物理网卡选择 RFC1918 地址，本机实测为 `192.168.1.49`，未被 VMware Host-Only 地址抢占。
3. `-Lan` 输出手机工作台与 `/mobile` URL，并在 `code/.tmp/wenmai-mobile-qr.png` 重新生成二维码；依赖缺失只显示安装/手动回退。
4. `/mobile` 使用既有 React 设计令牌，展示服务身份、三源布尔、viewport、触屏、DPR、HTTP Date 时钟差和真实触控目标测量。
5. 健康与能力请求独立失败/重试；`390x844` 与 `1440x900` 浏览器通过，页面横向溢出 0，关键目标最小高度 40px。

## 实现文件

- `code/frontend/src/styles/index.css`：设计令牌、基础样式和共享交互类。
- `code/frontend/src/components/`：布局、按钮、状态和反馈原语。
- `code/frontend/src/charts/`：图表 token、Recharts 图、网络 SVG 和空态框架。
- `code/frontend/src/charts/network/`：确定性力导向布局、边筛选、节点、边和图例模块。
- `code/frontend/src/features/results/`：结果头部、视图 Tab、导出和视图装配。
- `code/frontend/src/features/trends|keywords|citations|topics|papers/`：六个结果视图及详情。
- `code/frontend/src/features/topics/DirectionCard.tsx`：方向标题、强度、筛选入口、证据/边界/论文展开。
- `code/frontend/src/features/topics/DirectionRelatedPapers.tsx`：代表论文、相关论文理由、DOI 与详情入口。
- `code/frontend/src/features/topics/LegacyTopicList.tsx`：旧任务仅有 `suggestions` 时的兼容展示。
- `code/frontend/src/features/papers/PaperFilters.tsx`、`PaperRankings.tsx`、`PaperMetadataBadge.tsx`：论文筛选、当前结果排行和紧凑完整度状态。
- `code/frontend/src/components/ui/PaginationFooter.tsx`、`hooks/useVisibleItems.ts`、`lib/pagination.ts`：共享首屏数量、加载更多和当前显示/总数。
- `code/frontend/src/features/papers/PaperResultsList.tsx`、`PaperSelectionToolbar.tsx`、`PaperListItem.tsx`：论文选择、批量 BibTeX、列表和共享分页。
- `code/frontend/src/features/papers/PaperResultToolbar.tsx`、`PaperSelectionBanners.tsx`、`EmptyPaperState.tsx`：计数工具条、方向/排行范围提示和空态。
- `code/frontend/src/features/papers/PaperDetailContent.tsx`、`CopyCitationButton.tsx`、`PaperMetadataCompleteness.tsx`：论文详情、GB/T 单篇复制和五项完整度清单。
- `code/frontend/src/components/ui/PullToRefresh.tsx`、`lib/pullToRefresh.ts`：触摸下拉阈值、视觉反馈、ARIA live 与重复请求锁。
- `code/frontend/src/lib/bibtex.ts`、`gbtCitation.ts`、`clipboard.ts`、`paperSelection.ts`：导出、引用、剪贴板回退和 job 隔离纯逻辑。
- `code/frontend/src/features/todos/DirectionTodoPanel.tsx`：待办面板壳、筛选/排序、撤销时序、焦点循环、背景锁和导出入口。
- `code/frontend/src/features/todos/DirectionTodoItem.tsx`、`DirectionTodoAvailabilityNotice.tsx`：待办项、状态切换、关键词复制、失效/离线反馈和键盘激活。
- `code/frontend/src/features/todos/DirectionTodoToolbar.tsx`、`DirectionTodoClearAction.tsx`、`DirectionTodoUndoBar.tsx`、`DirectionTodoEmptyState.tsx`：搜索排序、清空确认、五秒撤销和空态入口。
- `code/frontend/src/features/search/`：检索表单、验证、来源选择和最近查询。
- `code/frontend/src/features/mobile/`：`/mobile` 页面控制器、四区诊断面板、健康/能力/设备/触控详情和失败重试。
- `code/frontend/src/hooks/useMobileDiagnostics.ts`、`lib/mobileDiagnostics.ts`：健康快照、HTTP Date 时钟差、viewport、三源布尔和 40px 触控目标汇总。
- `code/frontend/src/lib/analysis.ts`：趋势序列、关键词指标、图过滤和选题强度派生。
- `code/frontend/src/lib/diagnostics.ts`：引用诊断中文解释与恢复建议。
- `code/frontend/src/lib/paperMetadata.ts`：可空作者、DOI、来源、展示标题和元数据完整度。
- `code/frontend/src/lib/paperCollection.ts`：论文搜索、筛选、稳定排序和当前结果作者/期刊排行。
- `code/frontend/src/lib/analysisViewIds.ts`：六类视图 ID、类型和 URL 守卫。
- `code/frontend/src/lib/directionScope.ts`：方向到论文范围的稳定 ID、关键词和论文 ID 集合。
- `code/frontend/src/lib/directionTodos.ts`：v1→v2 迁移、严格校验、去重、状态、搜索、排序、Markdown 和撤销窗口。
- `code/frontend/src/lib/directionTodoAvailability.ts`：失效 job/结果与暂时无法校验的分类和中文标签。
- `code/frontend/src/hooks/useDirectionTodoAvailability.ts`：按唯一 job 校验结果可用性并支持重试。
- `code/frontend/src/hooks/useDirectionTodos.ts`：待办读取、加入、移除、恢复、状态和清空持久化。
- `code/frontend/src/lib/directionRelevance.ts`：方向相关度公式、理由、去重和稳定排序。
- `code/frontend/src/lib/jobState.ts`：任务/来源状态判断。
- `code/frontend/src/lib/workspaceErrors.ts`：API 与任务失败恢复状态。
- `code/frontend/src/api/client.ts`：FastAPI JSON 契约与中文错误映射。
- `code/frontend/src/hooks/useWorkspace.ts`：创建、轮询、取消、结果加载。
- `code/frontend/src/lib/storage.ts`：最近查询的 localStorage 持久化。
