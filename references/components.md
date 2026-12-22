# 底板组件清单

`assets/skeleton.html` 已经带的类。写页面自己的 `<style>` 之前先在这里找；能拼出来就不另起类名。颜色一律走 `data-tone`（clay / fig / sky / cactus / olive / heather / kraft / manilla），它给元素提供 `--tone`、`--tone-surface`（淡底）和 `--tone-ink`（可读文字色）三个变量。

先按 [阅读布局](reading-layouts.md) 选版式，再按每节的信息关系选组件；同一篇文章可以混用指标区、流程图、对比表和行动清单，见[文章解读](reading-layouts.md#文章解读)。页眉标题直接显示文字，主题、复制和窄屏目录由底板提供。默认字号下，桌面和手机的主题切换器可见外框均为 94 × 34px，图标 16px、中心间距 30px、选中底色 28 × 28px。触屏和窄屏保留 44 × 44px 按钮框，两端利用页眉留白。验收时点图标中心和底色两侧，确认不会误选相邻主题。普通报告保留桌面右侧目录，页眉标题和主题切换器与正文列左右对齐。右侧放不下目录时，页眉出现「目录」按钮，打开底板自带的章节菜单，标出当前章节，支持上下键、Home、End 和 Escape，选中或点外部后关闭。

## 首屏与文字

| 类 | 用途 | 最小片段 |
| --- | --- | --- |
| `.eyebrow` | h1 上方的范围或日期，保留原始大小写 | `<p class="eyebrow">领域 · 日期</p>` |
| `.lede` | h1 下的导语段 | `<p class="lede">影响、状态、下一步</p>` |
| `.metric-band` + `.stat-num` | 首屏 2–4 个关键数字 | `<div class="metric-band"><div><p>指标</p><p class="stat-num">2.4<small>%</small></p><p>说明</p></div></div>` |
| `.src` | 表格、图、数字组下面的来源行 | `<p class="src">来源：…；范围：…；查询于 …</p>` |
| `.hl` | 结论型 h1、h2 里唯一的答案词反色高亮；问题式和中性标题不用。折行时不遮上一行，打印保留底色 | `<h2>主因是<span class="hl">缓存</span></h2>` |
| `.smh-k` | 卡片顶部的 mono 编号/类别行，带 `--tone-ink` 时随列着色 | `<p class="smh-k">01 · 类别</p>` |

## 卡片与分组

### 容器几何规则

- `.card`、`.metric-band` 的指标单元、`.alert` 和 `.method-rail` 是内容卡，使用 `surface-card` 燕麦色填充、`rounded.lg` 圆角和无阴影。
- `.fig-box`、`.smh-panel-frame`、流程图外框和表格容器是证据面板，使用透明底、1px `hairline` 边框和 `rounded.none`。宽图可以放进 `.fig-scroll`，滚动容器不改变图表几何。
- 列表行、分隔带和表格保持平面，用细线表达分组，不套圆角卡片。

共享底板通过 `--container-card-radius` 和 `--container-chart-radius` 固定这两类半径。页面局部样式不应重新把证据面板设成圆角填充卡。

| 类 | 用途 | 最小片段 |
| --- | --- | --- |
| `.card` | 卡片，可选 `header` / `section` / `footer`；`data-size="sm"` 收紧内边距；`data-tone` 换淡底 | `<article class="card"><header><h3>标题</h3></header><section><p>…</p></section></article>` |
| `.card[data-variant="ink"]` | 反色暗卡，一页最多一块，放决定性结论 | `<div class="card" data-variant="ink">…</div>` |
| `.ev-grid` | 并排结论卡 + 可信度标签，`data-cols="2|3"` | 见 `patterns.md` 第 3 条 |
| `.ev-legend` / `details.ev-more` | 卡片组下的标签说明行 / 收起的证据块 | 同上 |
| `.smh-grid` | 两列卡片，720px 以下单列 | `<div class="smh-grid"><article class="card">…</article>…</div>` |
| `.smh-board` > `.lane` | 状态看板：每列一种状态，列底色取 `data-tone`，列内放小卡；默认 4 列，可用 `--lanes` 调整，900px 两列、520px 单列。工作台版式按可用宽度分列，详见下文。打印均为两列 | `<div class="smh-board"><div class="lane" data-tone="cactus"><h3><span class="badge" data-tone="cactus">已修复</span></h3><article class="card" data-size="sm"><h4>项名</h4><p class="smh-k"><code>id</code> · 次数</p><p>一句状态</p></article></div></div>` |
| `.comparison-grid` | 并排比较 2–3 个方案，各占等宽一列，手机单列；`.recommendation` 通栏写建议，放在最后 | `<div class="comparison-grid"><article class="card">方案 A</article><article class="card">方案 B</article><p class="recommendation"><strong>建议 A。</strong>理由</p></div>` |
| `.milestone-spine` | 有先后的阶段或步骤，自动编号 | `<ol class="milestone-spine"><li><strong>试点</strong><p>范围和放行条件</p></li><li><strong>推广</strong><p>…</p></li></ol>` |
| `.flow-path` | 从上到下的流程，编号自动连续，桌面和手机共用一份 HTML。`.flow-together` 放几项都要满足的独立条件，宽处并排、窄处叠放；`.flow-gate` 标出决定性的一步，一张图最多一处。放进 `.fig-box` | `<ol class="flow-path"><li><strong>提交前验证</strong><p>说明</p></li><li class="flow-together"><p>三项都要满足</p><ol><li><strong>查缺陷</strong><p>…</p></li><li>…</li></ol></li><li class="flow-gate"><strong>人工审批</strong><p>…</p></li></ol>` |
| `.incident-timeline` | 故障经过，一行一个时刻，红点连线。普通日程用 `.item-group` | `<ol class="incident-timeline"><li><strong>11:30</strong> 开始报错</li><li><strong>12:10</strong> 恢复</li></ol>` |
| `.item-group` > `.item` | 日程/列表行：`figure`（时间）+ `section`（标题、说明）+ `aside`（徽章） | `<div class="item-group"><div class="item"><figure><time>11-09</time></figure><section><h4>事项</h4><p>…</p></section><aside><span class="badge">完成</span></aside></div></div>` |
| `.alert` | 状态条/提示框：svg 图标 + `h4` + `section`；`data-variant="destructive"` 红色 | `<div class="alert"><svg…/><h4>当前状态</h4><section><p>…</p></section></div>` |
| `.with-rail` + `.method-rail` | 主栏 + sticky 口径侧栏（样本、定义、来源） | `<div class="with-rail"><div>主栏</div><aside class="method-rail">口径</aside></div>` |
| `details` / `.accordion` | 默认收起的细节；多个连排包 `.accordion` | `<details><summary>证据明细</summary><p>…</p></details>` |
| `details[data-long-details]` | 长明细：吸顶标题、表尾收起并返回标题 | 见下方「长折叠块」 |
| `.tabs` | 同一问题的不同视图，支持左右键、Home 和 End | 在 `[role=tablist]` 中用 `button[role=tab]`，将每个按钮的 `aria-controls` 指向对应 `[role=tabpanel]` 的 id。用 `aria-selected="true"` 标明默认页。面板在原稿中全部可见，打印与 Markdown 保留全部内容。 |
| `.dropdown-menu` | 由按钮打开的操作菜单，支持上下键和 Escape | 用 `<button popovertarget="actions">` 打开 `<div id="actions" popover role="menu">`。每项用 `button[role=menuitem]`，由页面绑定具体动作。 |
| `.popover` | 由按钮打开的说明，点外部或按 Escape 关闭 | `<div class="popover"><button class="btn" popovertarget="tip">说明</button><div id="tip" popover data-popover><p>…</p></div></div>` |
| `dialog.dialog` / `dialog.alert-dialog` | 需要读者先处理的确认或表单，由页面脚本调用 `showModal()` | `<dialog class="dialog"><header><h3>标题</h3></header><section><p>…</p></section><footer><form method="dialog"><button class="btn" data-variant="outline">取消</button><button class="btn">确定</button></form></footer></dialog>` |
| `.empty` / `.skeleton` | 没有数据时的空状态 / 加载中的占位条 | `<div class="empty"><p>没有记录</p></div>`、`<div class="skeleton"></div>` |
| `.breadcrumb` / `.avatar` | 当前位置 / 人名缩写 | `<nav class="breadcrumb" aria-label="位置"><ol><li><a href="#a">上级</a></li><li aria-current="page">当前</li></ol></nav>`、`<span class="avatar">QA</span>` |
| `pre > code` | 代码换行和复制，两个图标按钮位于代码上方，悬停显示名称 | `<pre data-wrap="on"><code>…</code></pre>`。并排草稿与源码见[阅读布局](reading-layouts.md)。 |

工作台版式用 `<body data-recipe="workbench">`，版心最大 100rem。屏幕上 `.smh-board` 按每列至少 12rem 自动换行，极窄时单列。此时 `--lanes` 和 900px、520px 两个断点不生效。打印时固定两列。例如 `<div class="smh-board"><section class="lane">待处理</section><section class="lane">已完成</section></div>`。拖动、键盘操作和保存由业务页面处理。

本清单里的组件在任何版式里都能用。`data-recipe` 只剩 `workbench` 一个值，旧报告里的其他值（如 `incident-report`、`triage-board`）在当前底板里没有样式。用 `scripts/rebuild_article.py` 重建旧报告时，`incident-report` 自动改成解释版式，`data-reading="verify"` 改成 `compare`。

## 长折叠块

展开后明显超过一屏的表格、日志或证据使用 `data-long-details`；由内容长度决定，不按固定行数启用。关键结论留在块外，完整明细默认收起；确需首屏展示的内容可加 `open`。不嵌套长折叠块。

```html
<details data-long-details>
  <summary>完整问题明细</summary>
  <div class="table-container" tabindex="0" role="region" aria-label="问题明细，可横向滚动">
    <table class="table sortable">
      <thead><tr><th>问题</th><th>状态</th></tr></thead>
      <tbody><!-- 完整数据行 --></tbody>
    </table>
  </div>
  <p class="src">来源、时间范围、查询日期</p>
</details>
```

底板自动注入「收起本节并返回标题」按钮，不手写重复按钮或另做悬浮入口。展开时标题吸附在页眉工具条下方；标题和表尾按钮都能收起当前块，将焦点与视口返回标题，其他块状态不变。原生 summary 的 Enter / Space 操作保留；关闭 JavaScript 后仍可通过标题展开收起。

沿用 `.table-container` 横向滚动，不给长块设置限高或内部纵向滚动。打印时展开长块、取消吸顶并隐藏按钮，打印后恢复原状态；Markdown 导出保留全部数据并跳过按钮。普通 `details` 打印时也会展开并恢复，但没有吸顶标题和尾部按钮。

## 标签与表单

| 类 | 用途 | 最小片段 |
| --- | --- | --- |
| `.badge` | 状态标签；`data-tone`、`data-variant="secondary|outline|destructive"` | `<span class="badge" data-tone="sky">处理中</span>` |
| `.btn` | 按钮；`data-variant="secondary|outline|ghost|link|destructive"`，`data-size="sm|lg|icon|icon-sm"` | `<button class="btn" data-variant="outline">导出</button>` |
| `.field` | 复选/表单行，改进清单用。`label` 里第一个子元素是复选框时，自动画成圆角勾选框，和第一行文字对齐，折行悬挂缩进，勾选后文字变灰；`role="switch"` 的开关不受影响 | `<div class="field"><label><input type="checkbox" /> 标准 —— 负责人</label></div>` |
| `.button-group` | 相邻的互斥选项，选中项写 `aria-pressed="true"` | `<div class="button-group" role="group" aria-label="范围"><button class="btn" data-variant="outline" aria-pressed="true">日</button><button class="btn" data-variant="outline">周</button></div>` |
| `.input` / `.label` / `.input-group` | 输入框与标签；`aria-invalid="true"` 标出错误 | `<label class="label">名称<input class="input" /></label>` |
| `.select` | 下拉选择。支持的浏览器里箭头和选项列表用底板样式，其余保留系统外观 | `<select class="select"><option>总馆</option></select>` |
| `.fieldset` / `input[role="switch"]` / `input[type="range"]` | 一组选项 / 开关 / 滑块 | `<fieldset class="fieldset"><legend>组名</legend><div class="field"><label><input type="checkbox" role="switch" /> 自动续借</label></div></fieldset>` |
| `.kbd` | 键位 | `<kbd class="kbd">⌘K</kbd>` |

## 表格

动态视图替换整个表格区（含查找栏和表格容器）后调用 `window.showMeTables(区块元素)`。此函数只为区块内的新表启用查找与排序，重复调用不会重复添加控件。`table[data-compare-max]` 的对比图仅在页面加载时初始化。静态表格自动初始化。更新数据时连表格一起替换，避免只换行后查找仍指向旧数据。

| 类 | 用途 | 最小片段 |
| --- | --- | --- |
| `.table-container` > `table.table` | 明细表；容器负责横向滚动，宽表必须包 | `<div class="table-container"><table class="table">…</table></div>` |
| `table.sortable` | 点击表头或按 Enter、空格切换排序，数字按数值 | `<table class="table sortable">` |
| `table[data-find-rows]` | 页内查找，打印与 Markdown 默认保留全表 | `<table class="table sortable" data-find-rows>` |
| `table[data-find-rows][data-preview-rows]` | 长表先显示指定条数，展开后可在中途收起 | `<table class="table sortable" data-find-rows data-preview-rows="6">` |
| `progress` | 表格里的比率条，原生元素，打印保留底色 | `<td><progress max="100" value="12.5">12.5%</progress></td>` |

**长表预览。** 需要查找的长表直接展示表头和前几行。用 `data-preview-rows` 指定正整数，先把最重要的记录排在前面。查找和排序作用于全表，预览跟随结果更新。结果不超过预览条数时隐藏按钮。展开后收起按钮停在屏幕底部，收起后可接着读下一节。打印和 Markdown 不受预览条数限制。关闭脚本时显示全表。

**筛选摘录。** 需要让读者单独交付筛选结果时，用 `data-find-rows="excerpt"`。输入查询词后勾选「仅交付匹配行」，打印和 Markdown 会一起保留查询词、命中数与匹配行。零命中时只保留表头和筛选说明。清空查询后恢复全表并取消勾选。[Git 清单样例](../examples/reports/README.md)涵盖这两种交付范围。

比较两个时期或组别时，给三列表加 `data-compare-max`，第一列是对象，后两列是同单位非负数。每个值只写在单元格一次，底板为两列生成等宽刻度，读屏、无 JS、打印和 Markdown 都能读原数。比例表通常用 100 作上限；金额等用明确的共同上限，在表题或紧邻的文字中标单位。缺值、超上限、单位混写或合并单元格时整表显示原数。

```html
<div class="table-container" tabindex="0" role="region" aria-label="两期占比">
  <table class="table" data-compare-max="100">
    <caption>已标注对话中的占比，满格 100%</caption>
    <thead><tr><th scope="col">任务</th><th scope="col">上期</th><th scope="col">本期</th></tr></thead>
    <tbody><tr><th scope="row">代码审查</th><td>15.8%</td><td>30.1%</td></tr></tbody>
  </table>
</div>
```

表格里的长标识符只在 `<wbr>` 处断行：在 `_`、`/` 后插 `<wbr>`。日期、提交号、数字等 16 个字符以内且不含空格和汉字的值，由底板标上 `data-short`，屏幕和打印都不从中间折断。列太多、A4 放不下时，打印改为允许折行，避免裁掉最右列。

### 共同刻度小图

要看同一指标在多个对象上的变化，给表格加 `data-compare-view="panels"`，并用 `data-compare-max` 指定所有小图的共同上限。每个数据行生成一幅图。首列写对象名，其余每列是一个系列，用单行表头命名。底板从零按原数计算条长，直接标出系列名和原数，并用主题色区分末列（本期/目标）与前面基线列。宽屏多列并排（4 组时桌面一行 4 列、中等宽度 2×2、手机纵排）；只有单个系列时自动收束为共享左基线的横向条形，不硬拉成宽卡。[可复制的馆藏示例](../examples/shared-scale.fragment.html)

整表选一种写法：非负数（`12.5`）、百分数（`62.5%`）或同分母分数（`9/20`）。例如 `<table class="table" data-compare-max="20" data-compare-view="panels">` 下的 `9/20` 占轨道的 45%。分数的整数分母须等于共同上限。用 `<caption>` 说明单位和分母，在表后标注来源。

读者可点击「原始数据表」核对原数，再点「返回图表」。两个视图共用标题、外框和固定位置的切换按钮。系统开启减少动态效果时直接切换。打印保留所选视图，Markdown 始终导出原表。关闭脚本、缺值、超上限、单位混写、分母不同或有合并单元格时，直接显示整张表。带合计行（`tfoot`）、排序或行查找的表也使用原表。

### 趋势、参考线和异常

等间隔的时间序列用 `data-compare-view="trend"`。一行一个时期，按时间从早到晚写，第一列为时期，后面每列为一个系列。格内写非负数或百分数，单位统一。趋势线按实际数值绘制，图例显示末期的精确值。横轴保留首尾两期，中间按可用宽度等间隔标注，每个标签对准自己的数据点。需要强调的系列在列头加 `data-compare-focus`，默认突出首个系列。「原始数据表」可切换到精确数据。从页首直接打印图表视图会得到趋势及全表，Markdown 包含每个原数。

```html
<table class="table" data-compare-max="7" data-compare-view="trend">
  <caption>月均 ANR 率。用户感知 ANR 参考线 <span data-compare-reference>0.47%</span></caption>
  <thead><tr><th>月份</th><th>全量 ANR</th><th data-compare-focus>用户感知 ANR</th></tr></thead>
  <tbody><tr><th>2026-10</th><td>5.67%</td><td>2.15%</td></tr>
         <tr><th>2026-11</th><td>5.52%</td><td>1.86%</td></tr></tbody>
</table>
```

参考线也可用于 `panels`。例如模块体量用万行为单位，表题写 `五个 Feature 合计 <span data-compare-reference>22.2</span> 万行`。标记内的数字使用与数据相同的单位，其余解释放在标记外。表题、参考线、打印和 Markdown 中的参考值都取自这一处。

要标记“末列高于第一数值列”的异常，在 `panels` 表上加 `data-compare-flag="last-above-first"`。例如表头写「模块 / Kotlin 编译 / Stub 生成」，表题说明单位为秒、Stub 耗时超过编译时标为异常。超出的行才用主题色强调末列，并在模块名后显示「异常」。相等不标记，导出的表格和打印也带有对应行名与标记。

## 图

图表沿用官方文章中常见的透明底板、零圆角和细线边界。图题、单位、图例、轴标签和状态信息使用 `--font-mono` 与 `--chart-meta-*` 令牌，分段进度条使用方形轨道和共享刻度。图表工具栏保留文本型操作，避免把图表包成带阴影的卡片。宽 SVG 在手机上继续横向滚动，窄图按内容提供窄版，打印时恢复完整图和原始数据。

| 类 | 用途 | 最小片段 |
| --- | --- | --- |
| `figure.fig-box` | 图的卡面 | `<figure class="fig-box">…<p class="src">来源</p></figure>` |
| `.fig-head` > `.fig-title` + `.fig-sub` | 图标题（写结论）+ 右侧单位/口径 | `<div class="fig-head"><span class="fig-title">结论</span><span class="fig-sub">单位 · 窗口</span></div>` |
| `.smh-bars` > `.b` | CSS 横条：`--w` = 值 ÷ 最大值；`.hot` 强调色只给一条、`.mine` 深墨；`data-tone` 按状态着色（压过 `.hot` / `.mine`） | `<div class="smh-bars" role="img" aria-label="…"><div class="b" data-tone="clay"><span>类别</span><i style="--w:100%"></i><b>4,206</b></div></div>` |
| `.smh-tracks` > `.b` | 共享刻度的分段进度条（如分端处理进度）：标签 + 轨道 + 右侧读数；段宽 `--w` = 段数量 ÷ 所有行最大总量，轨道底色即满刻度，各行长度可直接比较；段色 `data-tone`，不写 tone 为中性灰；零值段不输出；配 `.smh-legend` | `<div class="smh-tracks"><div class="b"><span>iOS</span><div class="t" role="img" aria-label="iOS：关闭 21，已解决 1，共 22"><i data-tone="cactus" style="--w:91.3%"></i><i data-tone="sky" style="--w:4.35%"></i></div><b>21/22 关闭</b></div></div><p class="smh-legend"><span data-tone="cactus">已关闭</span><span data-tone="sky">已解决</span></p>` |
| `.smh-stack` + `.smh-legend` | 堆叠条：段宽 `--w`、段色 `data-tone`；段内只写数字，段窄于 5rem 自动不显示数字，名称和占比写在图例 | `<div class="smh-stack" role="img" aria-label="A 62%，B 25%"><i data-tone="clay" style="--w:62.7%"><b>5400</b></i><i data-tone="cactus" style="--w:24.8%"><b>2133</b></i></div><p class="smh-legend"><span data-tone="clay">原生 62.7%</span><span data-tone="cactus">待发版 24.8%</span></p>` |
| `svg.smh-flow` + `.f-*` | SVG 流程/因果图。节点 `.f-node`（`.f-done` 已完成、`.f-hero` 当前重点、`.f-par` 虚线、`data-tone` 换描边）；文字 `.f-t` 标题、`.f-s` 说明（默认居中，加 `.f-start` 左对齐，`.f-em` 正文色加粗）；连线 `.f-line` + `.f-arrow` 箭头 | 完整 SVG 示例见 [patterns.md 的 Diagrams 节](patterns.md#diagrams-and-illustrations) |
| `svg.smh-trend` + `.t-*` | SVG 折线：`.t-axis` 轴、`.t-ev` 主线、`.t-us` 虚线对照、`.t-dot` 点、`.t-v` 数值、`.t-u` 单位、`.t-x` 横轴标签 | 同上，按需自画 |
| `.fig-scroll` | 宽 SVG 的横向滚动容器：SVG 保持最小宽度（默认 38rem，用 `--min` 改），手机上横滑而不是缩到读不了；打印时取消 | `<div class="fig-scroll" tabindex="0" role="region" aria-label="可横向滚动的图"><svg class="smh-flow" viewBox="0 0 760 330">…</svg></div>` |
| `.diagram-wide` / `.diagram-narrow` | 宽窄两版图，640px 以下只显示窄版；横图在手机上必须竖排才读得懂时用，否则用 `.fig-scroll` | `<svg class="diagram-wide">…</svg><svg class="diagram-narrow">…</svg>` |

## 版式约定（不用写类）

- `.card`、`.lane` 里的长英文标识符会自动断行（`overflow-wrap:anywhere`），不撑破卡片；表格例外，见上。
- 网格子项写 `minmax(0, 1fr)`，不写裸 `1fr`，否则长内容会撑宽整列。
