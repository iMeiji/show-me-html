# Anthropic 官方文章设计研究

本记录配合 [官方文章语料索引](anthropic-article-corpus-2026-12-20.md) 使用。研究时间为 2026-12-20，所有视觉结论只来自 Anthropic 或 Claude.dev 的一手页面和当前项目的离线成品。没有复制官方文章正文、图片、插画、品牌资产或专有字体。

## 语料范围

- `claude.dev/sitemap.xml` 记录 29 个 URL，其中 24 个是 Blog 文章。
- `www.anthropic.com/sitemap.xml` 记录 642 个 URL，筛出 News、Research 和 Engineering 入口关联的 517 篇文章。
- 额外读取四个官方入口页面，合并 canonical URL 和同域文章链接。
- 所有文章页面在采集时返回 HTTP 200，没有访问失败项。
- Engineering 入口会链接到 `/research/` 下的工程文章，索引保留这个入口关系，不按 URL 路径丢失栏目归属。

## 一手页面和 CSS 证据

| 页面 | 观察 |
| --- | --- |
| [Claude.dev Blog](https://claude.dev/) | 使用 Anthropic Sans、Anthropic Mono 角色变量，底色和主文字接近 `#faf9f5` 与 `#141413`，工程文章入口按 Agents、Engineering、Playbooks、Skills、Tutorials 分组。 |
| [Claude Code 团队代码评审](https://claude.dev/blog/solving-code-review-at-anthropic/) | 工程文章采用紧凑页眉、mono 导航、sans 标题、长文正文和局部代码/表格面板。 |
| [Anthropic News](https://www.anthropic.com/news) | 公告、产品、政策和安全内容共享中性基础，但分类、图像和文章元数据承担不同的信息角色。 |
| [Anthropic Research](https://www.anthropic.com/research) | 研究文章常使用数据图、科学插画和分类标签，颜色可以承担图表语义。 |
| [Anthropic Engineering](https://www.anthropic.com/engineering) | 工程入口中的文章与 Research 共用部分 canonical 页面，技术叙事、系统图和长文结构更重要。 |
| [Redesigning source control at Anthropic](https://www.anthropic.com/research/redesigning-source-control) | 作为工程文章代表，保留近黑文字、象牙背景和 mono 辅助信息，同时允许文章内容使用自己的图表层。 |

页面的动态 CSS 中可以看到这些角色变量和近似色阶

- `Anthropic Sans`、`Anthropic Serif`、`Anthropic Mono`
- `#141413`、`#faf9f5`、`#f5f4ed`、`#e8e6dc`、`#30302e`
- `#dedcd1`、`#c2c0b6`、`#3d3d3a`
- 近黑和象牙的亮暗主题切换
- 细线、局部色面、规则分组和较少的装饰性阴影

项目没有引入 Anthropic 的专有字体文件，使用 Source Serif 4、Inter 和 JetBrains Mono 作为公开替代栈，并保持相同的字体角色分工。

## 项目 CSS 审计快照

下面的数量来自 2026-12-20 对当前源码的词法盘点。selector 数量是按逗号分隔的规则片段计数，用来定位覆盖范围，不把它当作 CSS 解析器的语义统计。

| 文件 | 行数 | selector 片段 | 自定义属性声明 | 颜色字面量 |
| --- | ---: | ---: | ---: | ---: |
| `assets/skeleton.html` | 5,239 | 约 1,670 | 231 | 25 种 |
| `assets/developer-article.css` | 98 | 约 103 | 16 | 2 种 |
| `design-tokens.css` | 149 | 令牌导出文件 | 135 | 12 种 |

盘点后的语义分组如下

- `:root`、`.dark`、`.card[data-variant]` 和 `[data-theme]` 负责纸面、墨色、反色卡片、危险色、图表色、间距、字阶、圆角、边框和阴影的原始与派生令牌。
- `.page-chrome`、`.chrome-title`、`.chrome-actions`、`.theme-switch`、`.btn` 和焦点状态负责页眉、主题切换、复制和键盘反馈。窄屏把操作区扩大到至少 44 × 44 px。
- `#doc`、`.editorial`、`.lede`、`.src`、`.card`、`.alert`、`.badge`、`.reading-note`、`.table-container` 和 `.table` 负责文章版心、来源、证据面板和表格密度。
- `.row-finder`、`.row-toggle`、`.smh-*`、`.reading-*` 和图表状态负责搜索、排序、折叠、原表切换、代码和数据视图。它们只消费语义令牌，不重新定义页面底色。
- `.developer-article`、`.dev-*` 和 `.toc` 是开发文章配方。它们改变封面、目录和文章列布局，保留共享控件、正文、主题和打印契约。
- `@media print` 规则隐藏工具和装饰，展开需要披露的内容，保留表格、来源、图表和正文，并在 `afterprint` 恢复屏幕状态。

级联关系固定为底板令牌和基础元素 → 主题派生令牌 → 共享组件状态 → 文章布局配方 → 页面局部内容样式 → 打印覆盖。`design-tokens.css` 是 DESIGN.md 的导出参考，成品页面以内联 `assets/skeleton.html` 为实际来源，避免离线页面再依赖外部样式。

本轮还核对了几个容易被末尾覆盖掩盖的点

- 旧的蓝灰 raised shadow 字面量已移除，`--shadow-raised` 统一为无阴影，层级由暖色表面和细线承担。
- `assets/developer-article.css` 的打印背景和文字改用 `--paper`、`--ink`，不再在末尾用白色和单独墨色硬编码覆盖主题。
- 未发现浏览器拒绝的 CSS 声明。严格截图矩阵在亮色、暗色、390px 和打印均没有横向溢出。
- 文章重生成曾漏掉历史成品 `</main>` 后的清单同步脚本。候选输出已保留该局部行为，并通过勾选、Markdown 复制和打印恢复复测。

## 跨文章的共享基础

1. 页面先建立纸面和墨色，再在卡片、表格和代码面板中使用偏暖的表面层级。
2. 标题和界面控件偏 sans，长文正文和导语使用更有阅读节奏的 serif，来源、分类和代码使用 mono 或小字号 sans。
3. 边框和规则线承担结构说明，卡片圆角保持克制，阴影不承担主要层级关系。
4. 空间留白和正文版心稳定，图像、插画、图表和代码只在文章内容层变化。
5. 亮色、暗色、手机和打印都保留明确的文字、边框、焦点和操作状态。

图表是共享基础中的独立层。官方 Claude.dev 图表使用透明底、零圆角、细线边界、约 32px 图间距、16px 内边距和小号大写 mono 元信息。项目已将这些规则映射到 `--chart-*` 令牌，图题、轴、图例、状态和工具栏统一使用 mono，进度轨道改成方形平面处理，暗色模式采用更接近官方的近黑与 raised surface 层级。图表容器没有改变文章底板，也没有引入官方插画或下载功能。

细节复核后，来源行和目录标题使用共享的 mono 元信息令牌，按钮统一使用 `--radius-control`。这些规则只调整信息层和控件组件，不改变文章底板或内容结构。

## 按文章类型变化的规律

| 类型 | 可以复用的内容结构 | 不应全局化的部分 |
| --- | --- | --- |
| Claude.dev 工程实践 | 步骤、代码、验证命令、工作流和复盘表 | 某一篇文章的具体图形或章节顺序 |
| Anthropic Engineering | 系统说明、架构图、工程权衡和技术证据 | 单篇工程文章的插画和局部背景色 |
| Research | 数据、方法、图表、科学图像和研究限制 | 研究图的专属色彩和图像比例 |
| News、Safety、Policy | 时间、分类、责任边界、风险说明和来源 | 公告页面的产品宣传布局或政策页面的特殊段落结构 |

## 原型比较

原型使用同一份 `table-overflow-incident` 开发文章、同一内容、1440px 亮色和 390px 暗色视口。三种方案都通过严格溢出检查。

| 方案 | 结果 | 决策 |
| --- | --- | --- |
| serif 正文 + sans 标题和控件 + 16px 卡片圆角 | 长文层级清楚，标题和正文区别明显，暗色手机仍能区分正文、来源和代码面板 | 采用 |
| 全部正文改为 sans，并将卡片圆角提高到 20px | 没有溢出，但长文阅读节奏变弱，页面更像产品面板 | 不采用 |
| serif 正文，卡片圆角压到 8px，导语缩小 | 没有溢出，信息更紧，但失去官方文章常见的柔和纸面层级 | 不采用 |

## 项目落地边界

- 共享样式继续集中在 `assets/skeleton.html` 和 `assets/developer-article.css`。
- 报告片段可以使用内容语义需要的色彩、图表和差异标记，但不重新定义页面基础纸面和版心。
- 历史归档文件保持原样，新的 Claude Code 文章从原始来源和当前底板重新生成。
- 字体替代栈属于可验证的工程选择，是否引入任何专有字体或官方图形属于需要单独授权的产品选择。
