# Artifact Patterns

Use this reference to choose a structure that matches the content. HTML earns its keep when position, contrast, hierarchy, or interaction carries meaning.

## Comparison

Use for options, vendors, designs, approaches, architecture choices, tradeoffs, or recommendations.

- Layout: one column per option for 2-3 options; responsive grid for 4+ options.
- Normalize sections across options: framing, core idea, example, strengths, risks, cost, fit, verdict.
- Put hard metrics in the same row across options so scanning is fair.
- End with a recommendation or decision matrix; do not leave the reader to infer it.
- Avoid stacked prose sections that force the reader to hold every option in memory.

## Exploration and planning

Use for implementation plans, strategy options, project sequencing, technical approaches, or roadmap work.

- Start with the destination: goal, constraints, success criteria, and non-goals.
- Show phases as a timeline or lanes, not as a wall of bullets.
- Include a data-flow or system-flow diagram when more than two components interact.
- Separate decisions already made from open questions.
- Add acceptance checks near the relevant phase, not only at the end.

For architecture reviews, connect each experiment to the change it supports and each release criterion to a rollback action. [Architecture review guide](architecture-review.md)

Only when the user asks for an editorial long read, set `<body class="editorial">`. It pairs serif titles and chapters with a 40rem prose column, a left desktop outline, and full-width figures. Keep `h1`, `.lede`, and chapter headings directly inside the sections of `main#doc`. The [Claude article layout](https://claude.com/resources/articles/claude-duet-waitlist-lifted) informed this option.

## Code review and PR writeup

Use when diffs, modules, ownership, risk, or reviewer focus matters.

- Treat the diff or module map as the spine of the page.
- Put annotations in the margin or side panel so code remains readable.
- Group findings by severity and affected area.
- Include "where to focus review" and "what changed" as short framing blocks.
- For module maps, show boundaries, dependencies, and hotspots visually.
- Avoid repeating entire files with prose between every chunk.

## Reports, research, and explainers

Use for status reports, incident reports, concept explainers, feature deep-dives, or learning material.

- Start with the answer: summary, status, or core insight.
- Use sidebars for glossary, assumptions, data sources, and related links.
- Use timelines for incidents and progress reports.
- Use live demos, sliders, or small simulations when behavior matters.
- Separate "what happened", "why it matters", and "what changes next".
- Avoid decorative charts; every visual must answer a question.

### Incident and investigation reports

Reuse the skeleton's classes (`.eyebrow`, `.lede`, `.metric-band`, `.stat-num`, `.src`, `.card`, `.badge`, `progress`); page CSS only styles content components and never touches `html`, `body`, `.layout`, `main#doc`, or `.page-chrome`.

1. **结论先行的首屏。** 用一句话说清观测或结论，导语交代范围。下面是数据主导时可选的指标带，不是固定顺序；只有对判断有用的数字才展示。按读者任务选结构见 `reading-layouts.md`。

```html
<section>
  <p class="eyebrow">[领域] · [起止日期，注明时区]</p>
  <h1>[一句话结论：问题集中在 X，主因是 Y]</h1>
  <p class="lede">[影响谁、多大范围]。状态：<strong>[已缓解]</strong>，下一步：[谁做什么]。</p>
  <div class="metric-band" aria-label="关键数字">
    <div><p>[指标]</p><p class="stat-num">2.4<small>%</small></p><p>[说明]</p></div>
    <div><p>[指标]</p><p class="stat-num">1,234<small>次</small></p><p>[说明]</p></div>
    <div><p>[指标]</p><p class="stat-num">−30<small>%*</small></p><p>[说明]</p></div>
    <div><p>[指标]</p><p class="stat-num">3<small>/5</small></p><p>[说明]</p></div>
  </div>
  <p class="src">来源：[系统/报表名]；范围：[时间范围]；查询于 [日期 时区]。*衍生数字：由 A÷B 计算，原文未给出。</p>
</section>
```

2. **数据来源行。** 每张表、每个案例、每组数字后面紧跟一行 `.src` 小字：数据来源、时间范围、查询日期。不知道的写 `[DATA NEEDED: 来源与时间范围]`，不要省略整行。

3. **根因/证据卡带可信度标签，卡片不套框。** 并排卡片用 `.ev-grid` 包起来（两张写 `data-cols="2"`，三张写 `data-cols="3"`，宽屏固定三列）。卡片放标题、可信度标签和带适用范围的短结论，决定性证据与来源在卡片或组后常显。需要核对原文时用 `reading-pair`。组后可用一个折叠块按顺序保存完整日志和附加反例。不做悬停显示：触屏、键盘和打印都看不到。标签只用这一组固定词，第一组卡片下面放一行静态说明：

| 标签 | 含义 | badge |
| --- | --- | --- |
| 已实测 | 复现过或有对照实验 | `data-tone="cactus"` |
| 日志佐证 | 线上日志/指标直接支持，未复现 | `data-tone="sky"` |
| 推断 | 由间接证据推出，未直接观察到 | `data-tone="manilla"` |
| 待验证 | 假设，需要补数据或实验 | `data-variant="outline"` |

```html
<div class="ev-grid" data-cols="2">
  <article class="card">
    <header><h3>[结论 A]</h3><span class="badge" data-tone="cactus">已实测</span></header>
    <section><p>[两三行：机制、影响面、量级]</p></section>
  </article>
  <article class="card">
    <header><h3>[结论 B]</h3><span class="badge" data-tone="sky">日志佐证</span></header>
    <section><p>[两三行说明]</p></section>
  </article>
</div>
<p class="ev-legend" aria-label="标签说明">
  <span><span class="badge" data-tone="cactus">已实测</span>复现过或有对照实验</span>
  <span><span class="badge" data-tone="sky">日志佐证</span>线上日志或指标支持</span>
  <span><span class="badge" data-tone="manilla">推断</span>由间接证据推出</span>
  <span><span class="badge" data-variant="outline">待验证</span>需要补数据或实验</span>
</p>
<p class="src">[A 的决定性观测和出处]；[B 的关键日志行和出处]。</p>
<details class="ev-more">
  <summary>补充材料（2 项）</summary>
  <div>
    <h4>[结论 A]<span class="badge" data-tone="cactus">已实测</span></h4>
    <p>[推理过程：关键日志、复现步骤、对照数据，不重复卡片结论]</p>
    <p><strong>边界：</strong>[没覆盖到的情况]</p>
    <p class="src">来源：[系统]；范围：[时间范围]；查询于 [日期]。</p>
  </div>
  <div>
    <h4>[结论 B]<span class="badge" data-tone="sky">日志佐证</span></h4>
    <p>[证据]</p>
    <p><strong>边界：</strong>[边界]</p>
    <p class="src">来源：[系统]；范围：[时间范围]；查询于 [日期]。</p>
  </div>
</details>
```

同排卡片自然等高；窄屏自动单列。图标如需要，用一个字符或一个复用的 `<symbol>`，不要每张卡内嵌整段 SVG。

4. **表格里的条形图。** 比率列旁边加一列 `<progress>`，给它固定列宽，数字列保持右对齐、可排序。

```html
<table class="table sortable">
  <thead><tr><th>[分组]</th><th>失败率</th><th style="width:30%">分布</th></tr></thead>
  <tbody>
    <tr><td>[A]</td><td>12.5%</td><td><progress max="100" value="12.5">12.5%</progress></td></tr>
    <tr><td>[B]</td><td>3.1%</td><td><progress max="100" value="3.1">3.1%</progress></td></tr>
  </tbody>
</table>
<p class="src">来源：[系统]；范围：[时间范围]；查询于 [日期]。</p>
```

`max` 取本表最大值或 100，在 `.src` 里写明用的是哪个。

5. **可勾选的改进清单。** 按责任面分组（如客户端 / 服务端），每项一个复选框，写清标准、负责人和期限；没定的写 `[DATA NEEDED: 责任方与期限]`。清单保持展开。

```html
<h2>改进项</h2>
<h3>客户端</h3>
<div class="field"><label><input type="checkbox" /> [可度量的改动：指标 / 阈值] —— [负责人]，[期限]</label></div>
<div class="field"><label><input type="checkbox" /> [第二条] —— [DATA NEEDED: 责任方与期限]</label></div>
<h3>服务端</h3>
<div class="field"><label><input type="checkbox" /> [改动] —— [DATA NEEDED: 责任方与期限]</label></div>
```

## Document transformation

Use when the user provides a document and asks for HTML. Treat the document as source material, not as a layout template.

- Preserve the content contract: facts, evidence, formulas, terminology, caveats, and user-requested emphasis.
- Change the presentation contract when it helps: reorder around reader questions, decisions, evidence, or workflows.
- Start with the artifact's job, not the document's first heading.
- Pull out latent structure: comparisons, timelines, taxonomies, processes, actors, inputs/outputs, assumptions, risks, and open questions.
- Convert dense prose into diagrams, side notes, matrices, callouts, cards, filters, or navigation only when the structure becomes clearer.
- Keep original-order navigation or an appendix when traceability matters.

Common transformations:

- Paper or technical report: answer-first summary, method map, architecture diagram, evidence panels, key formulas, limitations, and "why it matters".
- Strategy or proposal: decision framing, option comparison, tradeoff lanes, milestones, owner/risk map, and go/no-go checks.
- Tutorial or guide: stepper, prerequisites, runnable examples, expected output, pitfalls, and troubleshooting.
- PRD or spec: user goals, flows, state map, requirement matrix, edge cases, and acceptance checks.
- Data analysis: key finding dashboard, chart grid, source table, methodology notes, and uncertainty/caveats.
- Long essay or memo: narrative spine, thesis map, glossary, side notes, counterarguments, and action takeaways.

Avoid a styled transcript where each source heading becomes the same heading plus a card. That is markdown with decoration, not an HTML artifact.

## Diagrams and illustrations

Use when structure is clearer as a drawing.

- For a process that runs top to bottom, including steps with parallel conditions, use `.flow-path` from [components.md](components.md). It reflows on phones without a second drawing. Do not hand-draw boxes and connectors with page CSS.
- Prefer inline SVG when the relations are the point: branches that rejoin, loops, architecture, state machines, and technical illustrations.
- Keep text selectable and meaningful; use `<title>` and `<desc>` for SVGs.
- Draw the main path boldly and secondary/error paths quietly.
- If there are many details, make the diagram navigational and show detail in a panel.
- Avoid diagrams with so many nodes that layout stops communicating.

### 多因一果

几个原因叠加出一个结果（例如三个原因共同耗尽地址空间）时，左列竖排原因节点，右侧放一个 `.f-hero` 结果节点，连线汇入结果。这张图的节点数和文字长度随内容变，不做成组件：复用 `.f-*` 类，坐标按内容算。每个原因节点三行：标题、证据数字、状态（`.f-em`）。外面包 `.fig-scroll`，手机上横滑。

```html
<figure class="fig-box">
  <div class="fig-scroll" tabindex="0" role="region" aria-label="可横向滚动的图">
    <svg class="smh-flow" viewBox="0 0 760 330" role="img" aria-label="[三个原因] 汇入 [结果]">
      <defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" class="f-arrow"/></marker></defs>
      <!-- 原因节点：高 92，间距 16；data-tone 按状态换描边色，未开始用 .f-par 虚线 -->
      <rect x="10" y="10" width="330" height="92" rx="10" class="f-node" data-tone="sky"/>
      <text x="26" y="38" class="f-t f-start">① [原因]</text>
      <text x="26" y="62" class="f-s f-start">[证据数字]</text>
      <text x="26" y="84" class="f-s f-start f-em">[状态]</text>
      <rect x="10" y="118" width="330" height="92" rx="10" class="f-node" data-tone="sky"/>
      <text x="26" y="146" class="f-t f-start">② [原因]</text>
      <text x="26" y="170" class="f-s f-start">[证据数字]</text>
      <text x="26" y="192" class="f-s f-start f-em">[状态]</text>
      <rect x="10" y="226" width="330" height="92" rx="10" class="f-node f-par"/>
      <text x="26" y="254" class="f-t f-start">③ [原因]</text>
      <text x="26" y="278" class="f-s f-start">[证据数字]</text>
      <text x="26" y="300" class="f-s f-start f-em">[状态]</text>
      <!-- 连线从各原因右缘中点汇到结果左缘 -->
      <line x1="340" y1="56" x2="428" y2="150" class="f-line" marker-end="url(#ar)"/>
      <line x1="340" y1="164" x2="428" y2="164" class="f-line" marker-end="url(#ar)"/>
      <line x1="340" y1="272" x2="428" y2="178" class="f-line" marker-end="url(#ar)"/>
      <rect x="432" y="118" width="318" height="92" rx="10" class="f-node f-hero"/>
      <text x="591" y="148" class="f-t">[结果]</text>
      <text x="591" y="172" class="f-s">[关键数字]</text>
      <text x="591" y="194" class="f-s">→ [表现出来的症状]</text>
    </svg>
  </div>
  <p class="src">来源：[系统]；范围：[时间范围]；查询于 [日期]。</p>
</figure>
```

一页有多张 SVG 时，`marker` 的 `id` 各取一个，不重名。

## Design systems and prototypes

Use when the request is about UI, tokens, components, motion, or interaction feel.

- Render actual component states, not screenshots or descriptions.
- Show variants in a contact sheet: size, intent, state, density, theme.
- For motion, expose timing/easing controls and show the resulting CSS/JS value.
- For flows, make only the decision points high fidelity; keep supporting screens lightweight.
- Include copy buttons when the artifact generates tokens, config, CSS, or specs.

## Decks and presentations

Use when the artifact will be walked through live.

- Build each slide as a full viewport section with arrow-key navigation.
- Keep one idea per slide.
- Vary slide types: thesis, chart, quote, diagram, before/after, decision, appendix.
- Show progress and current slide number.
- Support fullscreen and readable speaker-mode notes only if useful.
- Avoid making every slide the same card with different text.

## Pattern check

Before shipping, ask:

- Does the layout reveal the structure faster than markdown?
- Is the primary action or conclusion visually obvious?
- Would a reader know where to look first, second, and third?
- Is any interactivity essential, or is it just decoration?
- Can the artifact survive narrow screens and long content?
