# 文章解读验收：Claude Code 团队如何评审代码

用同一篇文章检查 Skill 改版后，读者能否更快找到结论、看懂流程、核对数字。保留两份不同时间的成品，不用新版底板覆盖它们。

| 对照 | 用途 |
| --- | --- |
| [早期样本](../../assets/example-claude-code-review.html) | 对照首屏层次、七层流程图和行动清单。它没有摘出复审图的全部数字，不作为数值验收基准。 |
| [2026-12-13 第二版](claude-code-review-2026-12-13-2.html) | 本次交付的原文件，含紧凑页眉、移动端流程、复审图表与原表切换、可导出进度的清单。生成时还调整过排版和页眉，因此这是人工确认的成品基准，不是单次裸提示词的输出。其中的流程图是页面自写的旧画法，新报告改用底板的 `.flow-path`。 |

## 复跑一次

在新会话里调用待测版本的 Skill，只输入下面这条请求。不要把验收答案或以前的会话附在提示词里。首次输出另存到仓库外；有人工调整时，把调整版和首次输出分开记录。

```text
/show-me-html https://claude.dev/blog/solving-code-review-at-anthropic/
```

原文为 2026-10-15 发布的 *How the Claude Code team does code review*。下列事实以 2026-12-13 查阅的版本为准。原文更新时先记录差异，再决定是否更新断言；无法取到原文时，标记本轮生成未验证。离线打开旧成品不能代替重新生成。

## 离线检查

在仓库根目录运行，需要 Python 3.9+ 和 Chrome 或 Chromium（可设置 `CHROME`）。默认测试只读已存档的第二版，不下载原文、不调用模型，不能据此判断当前 Skill 生成质量。没有浏览器时默认测试会跳过，指定候选文件时则报错。

```sh
python3 -m unittest discover -s tests -p test_article_explainer.py -v
```

比较新成品时，将 `candidate` 换成本机新文件的路径。截图写入不同目录，即使同名也不会覆盖基准。只运行自己生成或已核对的 HTML。

```sh
(
  set -e
  candidate='/path/to/new-report.html'
  baseline='examples/claude-code-review/claude-code-review-2026-12-13-2.html'
  out="$(mktemp -d)"
  printf '截图目录：%s\n' "$out"
  python3 scripts/shoot.py "$baseline" --matrix --strict --out "$out/baseline"
  python3 scripts/shoot.py "$candidate" --matrix --strict --out "$out/candidate"
  SMH_REVIEW_PAGE="$candidate" python3 -m unittest discover -s tests -p test_article_explainer.py -v
)
```

自动检查在 1440px 和 390px 下核对页面宽度、原文链接、可见正文与 Markdown 的关键数值。它只检查值是否出现，不判断分母、方向和归因，也不限定标题措辞、组件数量或配色。截图检查另覆盖暗色与打印。

## 人工判定

| 读者任务 | 通过条件 |
| --- | --- |
| 只看首屏，变化有多大？ | Claude Code 仓库 6–9 月合并 PR 数增至两倍以上，需回滚的比例相对下降超过 40%。不能写成下降 40 个百分点、回滚总数变少或 AI 的单独因果效果。 |
| 沿流程找出谁能放行 | 看得出提交前验证、缺陷评审、安全评审、CI、按风险审批、合并发布与恢复之间的关系。可信作者只改文案可能免人工审批；同一 PR 再改 CI 工作流就必须有人看。能区分内部规则和公开产品。 |
| 核对复审调整的效果 | 一轮通过 65% → 78%，至少五轮 8.9% → 1.5%，平均次数 2.08 → 1.32。次数与百分比不共用刻度；不能把收到实质性评论的比例 16% → 54% 当作通过率。 |
| 在手机上查数和操作 | 不靠缩小整页读图。对照图和原表，检查主题、目录、折叠与清单；勾选后复制 Markdown，核对进度、原数和来源。打印后页面恢复原状态。 |

记录：`日期 / Skill 提交及未提交改动 / 模型 / 原文版本 / 首次或调整后 / 自动检查 / 各项人工判定和差异`。涉及事实错误或操作失败时记录具体反例。仅更换图形或版式不算退步。
