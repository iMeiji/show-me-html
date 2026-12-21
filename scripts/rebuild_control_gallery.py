#!/usr/bin/env python3
"""Rebuild the ANR control-gallery sample from an external historical HTML.

The gallery is intentionally kept outside this repository because it contains
project-specific review material. Pass that historical HTML as the first
argument and an output path outside the repository as the second argument.
The wrapper repairs the reading-pair contract before handing the page to the
shared skeleton rebuild script.
"""

import argparse
import re
import tempfile
from pathlib import Path

from rebuild_article import rebuild


def fix_reading_pair(page):
    pattern = r'<div class="reading-pair" data-align="samples">.*?</div>\s*\n\s*<div class="tabs">'
    match = re.search(pattern, page, re.S)
    if not match:
        raise ValueError("ANR control gallery: reading-pair block not found")
    block = match.group(0)
    code = re.search(r'<figure class="smh-evidence">(.*?)</figure>', block, re.S)
    explanation = re.search(r'<div class="reading-sample">(.*?)</div>\s*</div>\s*<div class="tabs">', block, re.S)
    if not code or not explanation:
        raise ValueError("ANR control gallery: code or explanation material not found")
    explanation_body = explanation.group(1)
    explanation_caption = re.search(
        r'<figcaption>\s*<b>(.*?)</b>\s*<small>(.*?)</small>\s*</figcaption>',
        explanation_body,
        re.S,
    )
    explanation_source = re.search(r'<p class="src">(.*?)</p>', explanation_body, re.S)
    if not explanation_caption or not explanation_source:
        raise ValueError("ANR control gallery: explanation heading or source not found")
    explanation_body = re.sub(
        r'<figcaption>.*?</figcaption>\s*',
        '<h4>{}</h4><p class="reading-note">{}</p>'.format(
            explanation_caption.group(1).strip(), explanation_caption.group(2).strip(),
        ),
        explanation_body,
        count=1,
        flags=re.S,
    )
    source_text = explanation_source.group(1).strip()
    replacement = '''<section class="reading-pair">
    <header><h3>代码证据和解释并排</h3><p>代码只保留决定性路径，完整命令和原表仍可复制。</p></header>
    <div class="reading-explanation">
      {explanation}
    </div>
    <div class="reading-code">
      <figure class="reading-sample smh-evidence">{code}</figure>
      <p class="src">{source}</p>
    </div>
  </section>

  <div class="tabs">'''.format(explanation=explanation_body, code=code.group(1), source=source_text)
    return page[:match.start()] + replacement + page[match.end():]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="external historical ANR gallery")
    parser.add_argument("output", type=Path, help="rebuilt HTML, normally outside the repository")
    args = parser.parse_args()
    source = fix_reading_pair(args.source.resolve().read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="smh-control-gallery-") as directory:
        intermediate = Path(directory) / args.source.name
        intermediate.write_text(source, encoding="utf-8")
        print(rebuild(intermediate, args.output.resolve()))


if __name__ == "__main__":
    main()
