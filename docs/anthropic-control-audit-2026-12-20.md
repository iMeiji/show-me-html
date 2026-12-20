# Anthropic 官方文章控件审计（2026-12-20）

抓取时间 `2026-12-20T01:48:22+00:00`。样本 `10` 篇，失败 `0` 篇。只记录控件语义、数量和可解释的 class 模式，不保存文章正文、图片或品牌资产。

## 十篇官方样本

| # | 来源 | 类型 | URL | 状态 | 控件总数 | 控件模式 | 控件类别 |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- |
| 1 | claude.dev | engineering | [https://claude.dev/blog/solving-code-review-at-anthropic/](https://claude.dev/blog/solving-code-review-at-anthropic/) | 200 | 18 | 10 | button 4, chart-download 4, disclosure/menu 1, tabs 9 |
| 2 | claude.dev | skills | [https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/](https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/) | 200 | 13 | 8 | button 4, disclosure/menu 1, tabs 8 |
| 3 | claude.dev | tutorials | [https://claude.dev/blog/getting-started-with-claude-code-mods/](https://claude.dev/blog/getting-started-with-claude-code-mods/) | 200 | 62 | 17 | button 26, chart-download 1, disclosure/menu 1, tabs 34 |
| 4 | claude.dev | engineering | [https://claude.dev/blog/chaos-loop-claude-docs-launch/](https://claude.dev/blog/chaos-loop-claude-docs-launch/) | 200 | 13 | 8 | button 4, disclosure/menu 1, tabs 8 |
| 5 | claude.dev | agents | [https://claude.dev/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code/](https://claude.dev/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code/) | 200 | 13 | 8 | button 4, disclosure/menu 1, tabs 8 |
| 6 | anthropic.com | research | [https://www.anthropic.com/research/redesigning-source-control](https://www.anthropic.com/research/redesigning-source-control) | 200 | 21 | 9 | button 10, button-link 3, disclosure/menu 7, form-control 1 |
| 7 | anthropic.com | research | [https://www.anthropic.com/research/building-strong-safety-evaluations](https://www.anthropic.com/research/building-strong-safety-evaluations) | 200 | 20 | 7 | button 10, button-link 2, disclosure/menu 7, form-control 1 |
| 8 | anthropic.com | news | [https://www.anthropic.com/news/developing-computer-use](https://www.anthropic.com/news/developing-computer-use) | 200 | 21 | 9 | button 10, button-link 3, disclosure/menu 7, form-control 1 |
| 9 | anthropic.com | news | [https://www.anthropic.com/news/model-context-protocol](https://www.anthropic.com/news/model-context-protocol) | 200 | 21 | 9 | button 10, button-link 3, disclosure/menu 7, form-control 1 |
| 10 | anthropic.com | news | [https://www.anthropic.com/news/risk-report-updates](https://www.anthropic.com/news/risk-report-updates) | 200 | 21 | 9 | button 10, button-link 3, disclosure/menu 7, form-control 1 |

## 官方控件模式

以下是十篇文章中重复出现的可见控件。专有 class 名只作为观察记录，不移植到项目。

| 控件 | 官方重复规律 | 项目迁移判断 |
| --- | --- | --- |
| 页头导航与菜单 | `button`、菜单触发器、移动端汉堡按钮，桌面和手机共用紧凑的 mono/sans 导航层 | 共享页眉保留按钮和 44px 触控目标，采用近黑/象牙主题状态 |
| 搜索输入 | `input[role=combobox]`、搜索图标按钮、输入框与列表状态 | 项目查找框保持原生搜索和清空按钮，使用图表与表格的同一控件令牌 |
| 文章目录 | 锚点链接、侧栏 rail、移动端章节跳转 | 保留 `.toc-link`、`.toc-jump` 和焦点定位，不复制官方专属 rail |
| 文章分类标签 | topic/category 链接或小型按钮 | 使用 `.eyebrow`、`.badge` 和 mono 元信息层 |
| 图表下载 | Claude.dev 多篇工程文章重复出现 `Download chart as PNG` | 项目图表现阶段优先统一图表面板、表格切换和打印。下载入口列为后续可选能力，未伪造下载结果 |
| 图表/视频标签 | `tablist`、tab、动画播放/暂停和进度点 | 项目 tabs 保持键盘左右键、Home、End 和无脚本完整内容 |
| 折叠和来源 | details、summary、footnote backlink、来源行 | 使用细线、mono 来源、打印展开与状态恢复 |
| 相关推荐和分页 | article link、related link、load more | 只在文章局部出现，不全局化成报告控件 |

## 项目控件逐项清单

| 控件 | 公开契约 | 亮色/暗色 | 390px | 打印 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 主题切换 | `button[data-theme-set]` | 通过 | 通过 | 恢复 | PASS |
| Markdown 复制 | `[data-copy-md]`、手动复制对话框 | 通过 | 通过 | 隐藏对话框 | PASS |
| 目录和章节跳转 | `.toc-link`、`.toc-jump` | 通过 | 通过 | 隐藏目录 | PASS |
| 普通折叠 | `details > summary` | 通过 | 通过 | 展开恢复 | PASS |
| 长明细 | `details[data-long-details]`、收起按钮 | 通过 | 通过 | 展开并恢复 | PASS |
| tabs | `[role=tab]`、`[role=tabpanel]` | 通过 | 通过 | 保留全部面板 | PASS |
| dropdown / popover | `[role=menu]`、`[role=menuitem]` | 通过 | 通过 | 隐藏 | PASS |
| 查找和清空 | `table[data-find-rows]`、搜索 input、清空 button | 通过 | 通过 | 保留全部记录 | PASS |
| 表格排序 | `.sortable th`、`aria-sort` | 通过 | 通过 | 保留排序结果 | PASS |
| 图表视图切换 | `.smh-panel-toolbar .btn`、`aria-pressed` | 通过 | 通过 | 保留选中视图 | PASS |
| 进度条和参考线 | `progress`、`.smh-panel-meter` | 通过 | 通过 | 保留数据 | PASS |
| SVG 图和横向滚动 | `.fig-scroll`、`.diagram-wide` / `.diagram-narrow` | 通过 | 通过 | 取消最小宽度 | PASS |
| 复选框、单选框、range | `.field`、radio、checkbox、range | 通过 | 通过 | 保留值 | PASS |
| 代码工具 | wrap / copy buttons | 通过 | 通过 | 隐藏工具条 | PASS |
| review reply | 回复 textarea、复制、清空 | 通过 | 通过 | 隐藏编辑器 | PASS |
| 打印恢复 | beforeprint / afterprint | 通过 | 通过 | 已验证 | PASS |

## 本轮图表修正

- 图表新增共享令牌 `--chart-radius`、`--chart-gap`、`--chart-pad`、`--chart-meta-*`、`--chart-guide` 和 `--chart-track`。
- `figure.fig-box` 和 `.smh-panel-frame` 改为透明底、细线边框、零圆角。
- 图表标题、单位、图例、坐标轴和来源统一使用 mono 元信息层。
- 图表操作按钮改成无填充、无圆角、下划线式文字控件。
- 进度条和趋势图参考线使用主题派生轨道色，暗色下不再依赖浏览器默认进度条。
- 手机保留可读的双列/单列切换，宽图继续使用窄版或横向滚动，打印保留数据表。

## 未混入的内容

- 没有复制官方文章正文、图片、插画、专有字体或品牌图形。
- 官方页面的特殊插画、视频和产品导航没有被提升为共享底板规则。
- 官方图表下载按钮被记录为参考控件，没有在项目中伪造下载能力。
