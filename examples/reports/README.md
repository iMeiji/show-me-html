# 重建四份离线报告

在仓库根目录运行一条命令。需要 Python 3.9+、支持 `--attr-source` 的 Git，以及包含这些提交和完整历史的本地仓库。

```sh
python3 examples/reports/build_reports.py /tmp/reading-reports
```

把输出路径换成自己的目录即可。脚本使用工作树中的 `assets/skeleton.html` 和下表所列材料，生成四个带当天日期的单文件。目标目录若有同名成品，脚本会提示更换目录。重建和阅读都可离线完成，网络字体不可用时回退到系统字体。

| 输出文件 | 数据来源和核对方法 |
| --- | --- |
| `table-fix-review-YYYY-MM-DD.html` | `155dfd5` 的 `assets/skeleton.html` 第 558–564、1587–1589 行在各自判断旁常显。折叠区通过 `smh:diff` 展示与父提交 `19743e2` 的完整补丁（+9/−2）。 |
| `table-overflow-incident-YYYY-MM-DD.html` | 同一个单格表格，在 `19743e2` 和 `155dfd5` 的 390 px 视口下测得右缘差分别为 +15 px 和 −17 px。下方命令可重新获取几何数据。 |
| `git-change-lookup-YYYY-MM-DD.html` | 从 `git log --numstat` 读取截至 `1d425ec` 的 51 条文件记录，按提交拓扑顺序、同次提交内按路径排序后编号 `R001` 至 `R051`。每行含记录号、提交、文件路径、新增和删除行数。6 条二进制记录的行数为 `-`。 |
| `architecture-review-YYYY-MM-DD.html` | [Android 架构评审正文](architecture-review.fragment.html)节选自 2026-12-10 的项目报告。六项实验、四阶段放行与回退、五道决定题沿用报告的测量和提案。构建脚本读取随仓库保存的原表、图源和 SVG，只重新生成 HTML。 |

Git 清单先显示 6 行。展开全部 51 条后，滚到表格中段即可用底部按钮收起。查找 `R051` 时，屏幕显示一条记录，打印和 Markdown 默认保留 51 条。勾选「仅交付匹配行」后，两者都应含查询词、`1 / 51` 和这一条记录。清空查询后恢复原来的展开或收起状态。

## 修改关系图

普通重建会核对每个 `.mmd` 文件的 SHA-256 与配套 SVG 中记录的值，再把图和源文一起嵌入页面。成品可断网打开，读者可打印关系图，也可导出含图源的 Markdown。[模块依赖图源](diagrams/modules.mmd) · [阶段准入图源](diagrams/phases.mmd)

改动 `.mmd` 后，用本机 Chrome 或 Chromium 和 `mermaid@11.16.0` 包内的 `dist/mermaid.min.js` 重绘。将命令中的路径换为该文件的本地路径。脚本核对库文件的 SHA-256，重绘两张 SVG，然后可以重新生成报告。

```sh
python3 examples/reports/review_diagrams.py /path/to/mermaid/dist/mermaid.min.js
python3 examples/reports/build_reports.py /tmp/reading-reports-updated
```

用正文末尾的「复制评审回复」检查一个改选和一条章节批注。报告正文、关系图源及数据原表的导出使用页首的「复制为 Markdown」。[架构评审作者指南](../../references/architecture-review.md)

## 开发文章排版

运行 `python3 examples/reports/build_reports.py --developer-article /tmp/developer-reports` 可生成带目录、测量数据与复跑命令的桌面和手机复盘页。模板的制页步骤将 [样式](../../assets/developer-article.css) 嵌入成品，交付后可离线打开。桌面封面并排显示作者、分类和版本，移动端将分类移到标题上方，元数据按行显示。亮暗切换和 Markdown 导出在页首「阅读工具」中。[作者入口](developer_article.py) · [对照文章](https://claude.dev/blog/unhobbling-agent-harnesses/)

ANR 全控件样本保留在仓库外。拿到历史 HTML 后运行
`python3 scripts/rebuild_control_gallery.py <historical.html> <output.html>`，脚本会修正代码/解释双栏的阅读布局，再套用当前底板。截图仍使用 `python3 scripts/shoot.py <output.html> --matrix --strict`。

## 三份 Git 样本的布局依据

在同一个 `f95c6c3` 底板上做了两个评审原型：A 把两条判断放在正文，原文放在收起的附录；B 把每条判断与对应原文放在一起。两个原型的判断、两段摘录、完整补丁相同。离线 Chrome 中，390 px 下从第一条判断的标题下缘到源码第 559 行上缘，A 展开一次后相距 369 px，B 不用展开，相距 157 px；1440 px 下分别是 350 和 138 px。选 B 是为了让核对不必切换上下文，不是因为测过读者阅读速度。

同一修复和同一批 51 条记录也曾用 `answer-me-with-html` v0.6.4 交叉验证。沿用了参考页的代码标题栏和直接筛表，交付范围由读者明确选择。故障复盘以相同条件下的前后观测为中心。核对样本时，检查能否定位原文、解释复现边界、查到记录并按所选范围导出。

## 重跑溢出测量

```sh
python3 examples/reports/reproduce_overflow.py
```

测量需已安装 Chrome 或 Chromium，可设 `CHROME` 指向浏览器可执行文件。脚本从 Git 读取两个版本的底板，在临时位置构造相同的展开折叠区，复用 `scripts/shoot.py` 的 Chrome 驱动并屏蔽 HTTP/HTTPS 请求。输出包含视口宽度、两个右缘坐标和坐标差。修复前的差值应为正，修复后应为零或负。下表为 Chrome 158.0.8127.109 的实测读数。

| 提交 | 视口 | 表格容器右缘 | 折叠区右缘 | 差值 |
| --- | ---: | ---: | ---: | ---: |
| `19743e2` | 390 | 389 | 374 | +15 |
| `155dfd5` | 390 | 357 | 374 | −17 |
