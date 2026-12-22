#!/usr/bin/env python3
"""Rebuild a report from a historical HTML page and the current skeleton.

The historical page is the content source. Shared styles and scripts come from
the current skeleton. Unmarked page-local styles and the inline scripts placed
between ``</main>`` and the shared directory are copied verbatim, so an
article's diagram, print, and export behavior cannot disappear during a
bottom-board migration.
"""

import argparse
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKELETON = ROOT / "assets/skeleton.html"


def one(pattern, text, label):
    match = re.search(pattern, text, re.S)
    if not match:
        raise ValueError(f"{label}: no match")
    return match


def local_styles(source):
    styles = re.findall(r"<style\b[^>]*>.*?</style>", source, re.S)
    shared_markers = (
        "show-me-html owned visual system",
        "Reading desk:",
        "骨架扩展：",
    )
    return [tag for tag in styles if not any(marker in tag for marker in shared_markers)]


def local_scripts(source):
    after_main = source.split("</main>", 1)[1]
    before_toc = after_main.split("<!-- 右侧目录", 1)[0]
    return re.findall(r"<script\b(?![^>]*data-show-me)[^>]*>.*?</script>", before_toc, re.S)


def current_layout(body_open, main):
    """Map layouts that the skeleton has merged or dropped to the ones it still styles."""
    recipe = re.search(r'\s+data-recipe="([^"]*)"', body_open)
    if recipe and recipe.group(1) != "workbench":
        body_open = body_open.replace(recipe.group(0), "", 1)
        if recipe.group(1) == "incident-report" and "data-reading=" not in main.split(">", 1)[0]:
            main = main.replace("<main", '<main data-reading="explain"', 1)
    return body_open, re.sub(r'^(<main\b[^>]*\bdata-reading=)"verify"', r'\1"compare"', main)


def rebuild(source_path, output_path):
    source = source_path.read_text(encoding="utf-8")
    skeleton = SKELETON.read_text(encoding="utf-8")
    title = one(r"<title>(.*?)</title>", source, "title").group(1)
    chrome_title = one(r'<span class="chrome-title">(.*?)</span>', source, "chrome title").group(1)
    body_open = one(r"<body\b[^>]*>", source, "body").group(0)
    main = one(r"<main\b[^>]*>.*?</main>", source, "main").group(0)
    body_open, main = current_layout(body_open, main)

    skeleton = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", skeleton, count=1, flags=re.S)
    skeleton = re.sub(
        r'<span class="chrome-title">.*?</span>',
        f'<span class="chrome-title">{chrome_title}</span>', skeleton, count=1, flags=re.S,
    )
    skeleton = re.sub(r"<body\b[^>]*>", lambda _: body_open, skeleton, count=1)
    skeleton = re.sub(r"<main\b[^>]*>.*?</main>", lambda _: main, skeleton, count=1, flags=re.S)

    styles = local_styles(source)
    if styles:
        skeleton = re.sub(r"[ \t]*</head>", lambda _: "\n".join(styles) + "\n</head>", skeleton, count=1)
    scripts = local_scripts(source)
    if scripts:
        skeleton = skeleton.replace("<!-- 右侧目录", "\n" + "\n".join(scripts) + "\n      <!-- 右侧目录", 1)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(skeleton, encoding="utf-8")
    return output_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="historical report HTML")
    parser.add_argument("output", type=Path, help="rebuilt HTML, normally outside the repository")
    args = parser.parse_args()
    print(rebuild(args.source.resolve(), args.output.resolve()))


if __name__ == "__main__":
    main()
