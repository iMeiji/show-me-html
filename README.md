<div align="center">

# show-me-html

**An agent skill that turns long write-ups, reports, and research into polished, single-file HTML pages.**

English · [简体中文](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Agent Skill](https://img.shields.io/badge/agent-skill-8A2BE2)
![Single-file HTML](https://img.shields.io/badge/output-single--file%20HTML-E34F26)
![Offline ready](https://img.shields.io/badge/offline-ready-2EA44F)
![Light / Dark](https://img.shields.io/badge/theme-light%20%2F%20dark%20%2F%20system-555)

</div>

---

`show-me-html` is built on [hi-zhenyu/show-me-html](https://github.com/hi-zhenyu/show-me-html). It keeps the original skill's rules and references, and adds a ready-to-use visual base — `assets/skeleton.html` — so every generated page shares one consistent, shareable look with no external dependencies beyond optional, asynchronously loaded web fonts. The shared visual system follows the Anthropic-derived tokens in [`DESIGN.md`](DESIGN.md), with CSS custom properties exported in [`design-tokens.css`](design-tokens.css).

## ✨ Highlights

| | Feature | Details |
|---|---|---|
| 📄 | **Single self-contained file** | Inline CSS and JS. Send one `.html`, it just opens. |
| 🌗 | **Light / dark / system theme** | Three-state switch in the top bar; choice is remembered in `localStorage`. Printing always uses the light palette. |
| 🧭 | **Auto table of contents** | Section links on wide screens; a keyboard-accessible section picker on narrow screens. |
| ↕️ | **Sortable tables** | Add `class="sortable"` to a `<table>`; click or press Enter on a header. Understands `1,200`, `30%`, `12×`, and sorts Chinese with `localeCompare`. |
| | **Long tables** | Use `data-find-rows data-preview-rows="6"` to show six rows at first. Readers can expand and collapse the list. Search and sorting cover every row. Print and Markdown include the full table by default. |
| 📋 | **Copy as Markdown** | One click exports the page content to Markdown on the clipboard. |
| 🧩 | **Code block toolbar** | Wrap / copy buttons on every `pre > code`. |
| | **Git evidence** | Embed source lines from a pinned commit, validate inline `path:line` references, and show a real unified diff between two commits. [Draft syntax and commands](references/git-evidence.md). |
| 🔽 | **Details collapsed by default** | Keep decisive evidence, causal explanations, and the main lookup table visible. Collapse supplementary logs and full patches. |
| 🔤 | **Async web fonts, offline fallback** | Google Fonts (IBM Plex, Newsreader, Noto Serif SC) load asynchronously without blocking first paint; offline, `--font-serif`, `--font-sans`, `--font-mono` fall back to system fonts. |

**Choose a layout around the reader's task.** Keep findings beside their sources, trace an explanation in one column, or put a searchable table first. For before/after comparisons the template draws both values on one scale. An architecture review can show what each experiment supports, when to roll back, and which decisions need a reply. [Layout guide](references/reading-layouts.md) · [Architecture review guide](references/architecture-review.md) · [Build the four offline examples](examples/reports/README.md).

**For article explainers, choose a format for each section.** Reading order and visual form are separate decisions. For instance, lead with the numbers that show what changed, then map the review process so readers can see where people step in. [Article layout and checks](references/reading-layouts.md#文章解读)

## 🖼️ Preview

A report generated with this skill, in both themes:

| Light | Dark |
|---|---|
| ![Light theme preview](docs/images/preview-light.jpg) | ![Dark theme preview](docs/images/preview-dark.jpg) |

<details>
<summary><b>Click to expand the full-page preview</b></summary>

<p align="center">
  <img src="docs/images/preview-full-light.jpg" width="49%" alt="Full page, light" />
  <img src="docs/images/preview-full-dark.jpg" width="49%" alt="Full page, dark" />
</p>

</details>

Want to see the base itself? Open [`assets/skeleton.html`](assets/skeleton.html) directly in a browser. For a finished page, see [`assets/example-claude-code-review.html`](assets/example-claude-code-review.html) — a sample report on how the Claude Code team does code review (the screenshots above are taken from it).

[Compare the December 2026 snapshot and rerun the article acceptance case](examples/claude-code-review/README.md) with the same source URL. The offline checks work on the archived report or a new candidate.

## 📦 Install

### Recommended: `npx skills`

Install with the [vercel-labs/skills](https://github.com/vercel-labs/skills) CLI (requires Node.js 22.20+):

```bash
npx skills add iMeiji/show-me-html        # install into the current project
npx skills add iMeiji/show-me-html -g     # install globally
```

Pick the target agent(s) with `-a` / `--agent`, repeat it for several agents:

```bash
npx skills add iMeiji/show-me-html -a claude-code            # Claude Code only
npx skills add iMeiji/show-me-html -a codex                  # Codex only
npx skills add iMeiji/show-me-html -a claude-code -a codex   # several agents
npx skills add iMeiji/show-me-html -g -a claude-code -y      # global + non-interactive
npx skills add iMeiji/show-me-html --agent '*'               # every supported agent
```

Without `-a`, the CLI detects the agents installed on your machine and lets you choose. Common agent names:

| Agent | `--agent` | Global path (`-g`) |
|-------|-----------|--------------------|
| Claude Code | `claude-code` | `~/.claude/skills/` |
| Codex | `codex` | `~/.agents/skills/` |
| Cursor | `cursor` | `~/.cursor/skills/` |
| Gemini CLI | `gemini-cli` | `~/.gemini/skills/` |
| GitHub Copilot | `github-copilot` | `~/.copilot/skills/` |
| OpenCode | `opencode` | `~/.config/opencode/skills/` |
| Windsurf | `windsurf` | `~/.codeium/windsurf/skills/` |

See the full list in the [supported agents](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) doc. By default the CLI keeps one copy and symlinks it into each agent's folder; add `--copy` to copy files instead.

Manage it later with `npx skills list`, `npx skills update`, and `npx skills remove`. The CLI collects anonymous usage data; set `DISABLE_TELEMETRY=1` to opt out.

### Alternative: manual install

Copy the whole folder into your skills directory:

```bash
git clone https://github.com/iMeiji/show-me-html.git
mkdir -p ~/.agents/skills
cp -R show-me-html ~/.agents/skills/show-me-html
```

Then start a new session. Agent tools that support the `SKILL.md` skill format (for example Claude Code or Cursor) can pick it up from their skills folder — check your tool's docs for the exact path it scans.

## 🚀 Usage

Just ask for an HTML artifact; the skill decides when HTML beats Markdown. Example prompts:

- "Use show-me-html to turn this research into a report."
- "Make this incident write-up an HTML page I can share with the team."
- "Compare these three options side by side as an HTML page, with a sortable table."
- "用 show-me-html 把这份调研整理成报告"

<details>
<summary><b>What the skill does under the hood</b></summary>

1. Locks a short brief: purpose, audience, content shape, visual direction, interactions, chart strategy.
2. Reads only the relevant files in `references/`.
3. Starts from `assets/skeleton.html` and replaces only `<main id="doc">`, `<title>`, and `.chrome-title` — the page structure still follows the content, not a fixed template.
4. Marks missing values as `[DATA NEEDED: ...]` and labels any derived numbers.
5. Self-reviews against `references/interface-quality.md` and runs `scripts/shoot.py --matrix`: light, dark, 390px phone and print screenshots plus an overflow report.
6. Saves as `<slug>-YYYY-MM-DD.html` (generation date).

</details>

## 🗂️ Project structure

```text
show-me-html/
├── SKILL.md                    # Skill entry: rules, workflow, local additions (Chinese)
├── assets/
│   ├── skeleton.html           # Visual base: CSS, theme / TOC / sort / copy scripts
│   └── example-claude-code-review.html  # Sample output (not a template)
├── DESIGN.md                   # Anthropic-derived visual analysis and tokens
├── design-tokens.css           # Exported CSS custom properties
├── scripts/
│   ├── evidence.py             # Resolve excerpts, citations and diffs from Git commits
│   ├── shoot.py                # Screenshots (full page or per element, 2×) + overflow check; stdlib + Chrome only
│   └── collect_anthropic_corpus.py # Rebuild the first-party article metadata index
├── examples/reports/           # Rebuild four single-file reports
├── references/
│   ├── architecture-review.md  # Experiments, release criteria, rollbacks and reader decisions
│   ├── components.md           # Class list of the skeleton's ready-made components
│   ├── interactive-tools.md
│   ├── interface-quality.md
│   ├── math-and-data.md
│   ├── patterns.md
│   └── visual-direction.md
├── docs/
│   ├── anthropic-article-corpus-2026-12-20.md    # First-party article index and findings
│   ├── anthropic-article-corpus-2026-12-20.json   # Machine-readable metadata index
│   ├── anthropic-article-design-study-2026-12-20.md # Cross-article visual study
│   └── images/                 # README screenshots
├── README.md
├── README.zh-CN.md
├── NOTICE
└── LICENSE
```

## 🙏 Credits

Based on **[hi-zhenyu/show-me-html](https://github.com/hi-zhenyu/show-me-html)** by Zhenyu Huang (MIT). What this project changes:

- `SKILL.md`: original text kept as-is; `name` changed, and a short Chinese "local additions" section appended (default visual base, async web fonts with offline fallback, no fabricated data, details collapsed, redaction, sortable tables, component list, screenshot self-check, when to skip ECharts).
- Added `assets/skeleton.html`: the CSS visual system and shell scripts come from a page generated by show-me-html; Google Fonts async loading is kept, with system font stacks as the offline fallback, and a native sortable-table script was added. Extra components on top: status board (`.smh-board`), toned bars, stacked bar (`.smh-stack`), scroll box for wide SVGs (`.fig-scroll`).
- Wide interactive boards use `body[data-recipe="workbench"]` with `.smh-board`. Call `showMeTables(container)` after replacing a table section to enable search and sorting on new tables.
- Added `scripts/shoot.py`: headless-Chrome screenshots (themes, phone width, print, per element) and an overflow report.
- Local reference guides cover the component library, reading layouts, Git evidence and architecture reviews. `patterns.md` includes report layouts and a many-causes-one-effect SVG example.

See [NOTICE](NOTICE) for details.

## 📄 License

[MIT](LICENSE). The original copyright of Zhenyu Huang is retained.
