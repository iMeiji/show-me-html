# show-me-html 项目协作规范

本文件适用于整个仓库。默认用中文沟通。单份报告的定制留在报告内，通用能力维护在共享底板里。

## 从哪里改

- **制作报告**时先读 `SKILL.md` 的「本地补充说明」。复制 `assets/skeleton.html`，替换 `<title>`、`.chrome-title` 和 `main#doc`。底板里不写入具体业务数据。
- **修改通用控件**时改 `assets/skeleton.html`，再从源材料重建样本。先查 `references/components.md`，按 `references/reading-layouts.md` 选择布局。交互和无障碍要求见 `references/interface-quality.md`。
- **调整使用方式**时同步受影响的组件说明、示例和测试。技能的本地约定写入 `SKILL.md` 的「本地补充说明」，保留上游正文与署名。涉及公开用法时核对中英文 README。
- 开工先看 `git status`，保留已有修改。提交前用 `git diff --cached` 核对范围，只提交本轮获准的内容。
- 实现功能或排查问题前，若有 `docs/solutions/`，可按分类目录及文档头的 `module`、`tags`、`problem_type` 检索已有结论。

## 报告与控件

- 按读者的问题组织首屏。结论、关键数据和决定性原文就近展示。用 `.src` 标注来源、时间范围和查询日期，缺失值明确标记。源码引用按 `references/git-evidence.md` 固定到具体提交。
- 保留各阅读布局的版心、页边距和主题变量。页面样式只作用于局部内容。标题、表格、来源行和展开后的明细两侧对齐，宽表只在自身容器横向滚动。
- PC 和手机共用一套图标、按钮及交互状态。默认字号下页眉高 55 px、主题切换器高 34 px、表格搜索框高 38 px。窄屏页眉按钮和目录的点击区域至少 44 × 44 px。长标题优先省略，避免挤压操作区。
- 操作用原生按钮，导航用链接。图标按钮提供可访问名称，键盘焦点清晰可见。长附录用 `details[data-long-details]`，支持从中部和末尾收起，收起后焦点回到标题。
- 长查找表可用 `data-find-rows data-preview-rows="6"`，按内容调整行数。搜索和排序覆盖全表。打印与 Markdown 默认保留全部记录，只有读者明确勾选「仅交付匹配行」时才导出筛选结果。
- 图表与原始数据共用一张源表和同一个切换按钮。切换时保持按钮位置、尺寸和焦点，打印保留所选视图，Markdown 保留原表。脚本不可用时仍能读表。
- 图表切换动画允许中途反向。先读取面板当前可见高度，再取消旧动画、切换内容并测量目标高度。开启「减少动态效果」时直接切换。

## 验证与交付

按改动范围验证。纯文档改动核对路径和命令。修改底板、交互或生成脚本时，优先在 `tests/` 用现有离线 Chrome 测试复现问题。通用底板改动可在仓库根目录执行以下检查。需要 Python 3.9+、支持 `--attr-source` 的 Git、完整仓库历史及 Chrome 或 Chromium，可用 `CHROME` 指定浏览器路径。

```sh
(
  set -e
  python3 -m unittest discover -s tests -v
  out="$(mktemp -d)"
  python3 examples/reports/build_reports.py "$out"
  for page in "$out"/*.html; do
    python3 scripts/shoot.py "$page" --matrix --strict --out "${page%.html}-shots"
  done
)
```

- 以上命令重建四份示例。修改开发文章排版时，在新输出目录用 `--developer-article` 重建对应样本，详见 `examples/reports/README.md`。
- 对实际交付的 HTML 也执行上面的截图命令，检查桌面亮色、暗色、390 px 手机和打印。查看截图并实际操作受影响的控件。涉及导出时回读 Markdown 和 PDF，核对行数、原值、来源和打印后的状态恢复。
- `scripts/shoot.py` 的 `render()` 默认模拟减少动态效果。验证动画时，渲染后显式设置 `prefers-reduced-motion: no-preference`，在动画中途反向操作。参考 `tests/test_reading.py` 的 `test_panel_reversal_starts_at_the_visible_height`，按动画进度取样，避免固定等待。
- 成品默认是可离线阅读的单文件，命名为 `<slug>-YYYY-MM-DD.html`，同日重名加序号。清理敏感信息，报告、截图和临时产物放在仓库外。交付时说明实际验证范围和未验证项，区分本地提交与远端推送。
- **Claude.dev 固定回归样本。** 修改共享底板、设计令牌、文章配方或交互控件后，必须重新生成并验收 `https://claude.dev/blog/solving-code-review-at-anthropic/` 对应的 Claude Code 文章样本。至少运行亮色、暗色、390px 手机和打印截图矩阵，并运行 `SMH_REVIEW_PAGE=<candidate> python3 -m unittest discover -s tests -p test_article_explainer.py -v`。候选 HTML 放在仓库外，交付时返回绝对路径。若改动涉及图表、代码、表格、折叠、标签页、筛选、Markdown 或打印，必须在该样本上实际操作受影响控件后再交付。

## Design system

- Follow DESIGN.md for the Anthropic-derived color, type, spacing, radius and component tokens.
- Use the exported design-tokens.css variables through var(...) in shared styles. Keep the Anthropic Serif/Sans/Mono substitutes documented in DESIGN.md.
- Keep page content and report structure specific to the project. Reuse the shared hairline rules, card surfaces and dark bands without copying Anthropic's product copy or page story.
- The skeleton keeps its own paper colors (light `#f0efeb` / `#1c1c1a`, dark `#1c1c1a` / `#f0efeb`) and serif h1/h2. See "Project overrides" in DESIGN.md before changing either.
