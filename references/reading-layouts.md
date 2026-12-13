# 先选读法，再选组件

先写一句读者要完成的动作。用这个动作决定首屏要看什么。复制 `assets/skeleton.html`，改 `<title>`、`.chrome-title` 和 `main#doc`；在 `main` 上可加 `data-reading` 调整版心。没有合适的值就不加，直接按材料组织语义 HTML。它们是读法，不是三种报告模板。

| 读者来做什么 | 首屏与正文 | 现成写法 |
|---|---|---|
| 核对一项判断 | 结论和最短的决定性证据同时可见；两个不同的判断各配一处原文。完整补丁或日志才收起。 | `data-reading="verify"`。用 `<section class="reading-pair"><header><h2>判断</h2></header><div>解释</div><div>证据</div></section>`。标题横跨两栏，手机先读解释再读证据。Git 证据见 `git-evidence.md`。 |
| 理解为什么 | 开头给现象和当前解释。把对照条件、观测和推断按因果关系写，未知影响用一句 `.reading-note` 点明。没有时间顺序就不画时间线。 | `data-reading="explain"`；一栏短段落，必要时嵌入对照表或原文。 |
| 找到一条记录 | 查找入口和数据优先。先给口径，不先铺指标卡。窄屏只让表格容器横滚，键盘可进入。 | `data-reading="lookup"`。在 `.table-container[tabindex="0"]` 内用 `<table class="table sortable" data-find-rows>`，配 `thead`、`tbody` 和有意义的列名。长表可加 `data-preview-rows="6"`，默认交付全表，见[长表预览和筛选摘录](components.md#表格)。 |
| 判断哪几项增长或下降 | 同一行对齐两期，显示原数、时期和单位。用同一满刻度表达大小，说明分母；分母或单位不同时分开。只查一个费用或阈值时用普通表。 | `data-reading="compare"`。逐行查两个原数用 `table[data-compare-max]`。要横向比较多个对象的变化，给同一张表加 `data-compare-view="panels"`，见[共同刻度小图](components.md#共同刻度小图)。 |

**检查目录。** 只读标题，能否找出每项独立问题的入口？换了统计对象、计价口径或要核对的实现时，给它自己的标题。在数字首次出现处交代会改变其含义的口径。例如单日峰值不是日常状态，请求费用的标价估算不是实付。因果结论同样写明对照条件是否也变了。技术摘要若把两个实现环节连成一句，短链并列指向两处原文，读者可按需深入。

**组合问题。** 两个可分别阅读的短节可放在 `<div class="reading-grid"><section><h2>…</h2>…</section><section>…</section></div>`。每节有足够宽度才并排，末尾来源行（`.src` 或 `footer`）自动贴齐底边。按手机上希望读者看到的顺序写 HTML。连续因果、长代码和需通栏核对的记录沿单列阅读。其他任务可选择列表、对齐的比较列或 `patterns.md` 中的结构。

**双栏按内容对齐。** `data-reading` 模式下表格统一用无外框细线样式；首列是项目名、其余全是数值时，用 `class="table table-numeric"` 让数值和列标题靠右，混排表只在数值列加 `.num`。并排比较两张表时，在 `.reading-grid` 上加 `data-align="tables"`。每个 `section` 依次给出 `h2`、（可选）一句解读、`.table-container`、来源（还有补充说明时放进同一个 `footer`）。长标题或说明会把两栏的表格一起下移。

比较草稿与源码时，用 `.reading-pair[data-align="samples"]`。先写一个通栏 `header` 放标题与导语，再写两个 `div`，各含一份材料和一行来源。草稿用 `<figure class="reading-sample"><figcaption><b>草稿名</b><small>文件或行号</small></figcaption><pre><code>…</code></pre></figure>`（行号用 `.line-label`，高亮行用 `<mark>`），源码用 Git 摘录。宽屏核对两份材料及来源的顶边，再用窄屏检查续行是否仍落在代码栏内。

**自检做一次真实任务。** 不用鼠标找到一处证据或记录。用同一份内容检查桌面和 390px 手机：从页首找到答案，确认首次出现的数字和口径能一起读。导出 Markdown 并打印实际 PDF，回读表题、分母、原数、来源及适用的代码行。若结论与依据不能同看、路径被改写、表格漏行，截图即使没有溢出也不算通过。
