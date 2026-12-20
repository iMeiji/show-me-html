#!/usr/bin/env python3
"""Inventory first-party Anthropic article controls without saving article copy.

The audit records URLs, access status, control semantics and visual class patterns.
It deliberately omits article prose, images and brand assets.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen


SAMPLES = [
    ("claude.dev", "engineering", "https://claude.dev/blog/solving-code-review-at-anthropic/"),
    ("claude.dev", "skills", "https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/"),
    ("claude.dev", "tutorials", "https://claude.dev/blog/getting-started-with-claude-code-mods/"),
    ("claude.dev", "engineering", "https://claude.dev/blog/chaos-loop-claude-docs-launch/"),
    ("claude.dev", "agents", "https://claude.dev/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code/"),
    ("anthropic.com", "research", "https://www.anthropic.com/research/redesigning-source-control"),
    ("anthropic.com", "research", "https://www.anthropic.com/research/building-strong-safety-evaluations"),
    ("anthropic.com", "news", "https://www.anthropic.com/news/developing-computer-use"),
    ("anthropic.com", "news", "https://www.anthropic.com/news/model-context-protocol"),
    ("anthropic.com", "news", "https://www.anthropic.com/news/risk-report-updates"),
]


INTERACTIVE = {"button", "input", "select", "textarea", "summary", "details", "progress"}
ROLES = {"button", "tab", "menuitem", "combobox", "listbox", "switch", "slider", "link"}


def _clean_classes(value: str) -> list[str]:
    return [item for item in value.split() if not re.search(r"_[A-Za-z0-9]{5,}$", item)]


def _label(attrs: dict[str, str]) -> str:
    for key in ("aria-label", "title", "placeholder", "data-label", "data-component"):
        if attrs.get(key):
            return attrs[key].strip()
    return ""


def _kind(tag: str, attrs: dict[str, str]) -> str | None:
    role = attrs.get("role", "")
    classes = " ".join(_clean_classes(attrs.get("class", "")))
    data_component = attrs.get("data-component", "")
    if "fig-dl" in classes or "download" in attrs.get("aria-label", "").lower():
        return "chart-download"
    if tag in {"details", "summary"} or attrs.get("aria-haspopup"):
        return "disclosure/menu"
    if role in {"tab", "tabpanel"} or "tab" in classes:
        return "tabs"
    if role in {"combobox", "listbox"} or tag in {"select", "textarea"}:
        return "form-control"
    if tag == "input" or role in {"switch", "slider"}:
        return "form-control"
    if tag == "progress":
        return "progress"
    if tag == "button" or role == "button" or data_component == "Button":
        return "button"
    if tag == "a" and (role == "button" or attrs.get("data-component") == "AnchorButton"):
        return "button-link"
    return None


class ControlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.controls: list[dict[str, object]] = []
        self.in_nav = 0
        self.in_figure = 0

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        attrs = {key: value or "" for key, value in attrs_list}
        if tag == "nav":
            self.in_nav += 1
        if tag == "figure":
            self.in_figure += 1
        kind = _kind(tag, attrs)
        if kind:
            classes = _clean_classes(attrs.get("class", ""))
            self.controls.append(
                {
                    "kind": kind,
                    "tag": tag,
                    "label": _label(attrs),
                    "role": attrs.get("role", ""),
                    "variant": attrs.get("data-variant", ""),
                    "component": attrs.get("data-component", ""),
                    "classes": classes[:4],
                    "in_nav": bool(self.in_nav),
                    "in_figure": bool(self.in_figure),
                }
            )

    def handle_endtag(self, tag: str) -> None:
        if tag == "nav" and self.in_nav:
            self.in_nav -= 1
        if tag == "figure" and self.in_figure:
            self.in_figure -= 1


def fetch(url: str) -> tuple[int, str, str]:
    request = Request(url, headers={"User-Agent": "show-me-html-anthropic-control-audit/1.0"})
    with urlopen(request, timeout=30) as response:
        body = response.read().decode("utf-8", "replace")
        return response.status, response.geturl(), body


def compact_controls(controls: list[dict[str, object]]) -> list[dict[str, object]]:
    seen: set[tuple[object, ...]] = set()
    result = []
    for control in controls:
        key = (
            control["kind"],
            control["tag"],
            control["label"],
            control["role"],
            control["variant"],
            tuple(control["classes"]),
        )
        if key in seen:
            continue
        seen.add(key)
        result.append(control)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("docs/anthropic-control-audit-2026-12-20.json"))
    args = parser.parse_args()
    crawled_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    pages = []
    failures = []
    for source, section, url in SAMPLES:
        record: dict[str, object] = {"source": source, "section": section, "url": url}
        try:
            status, final_url, html = fetch(url)
            parsed = ControlParser()
            parsed.feed(html)
            controls = compact_controls(parsed.controls)
            record.update(
                {
                    "status": status,
                    "final_url": final_url,
                    "redirected": final_url.rstrip("/") != url.rstrip("/"),
                    "control_count": len(parsed.controls),
                    "control_patterns": len(controls),
                    "counts": dict(Counter(item["kind"] for item in parsed.controls)),
                    "controls": controls,
                }
            )
        except Exception as exc:  # pragma: no cover - network failure is recorded, not hidden
            record.update({"status": None, "final_url": "", "redirected": False, "error": f"{type(exc).__name__}: {exc}"})
            failures.append(record)
        pages.append(record)
    result = {
        "crawled_at": crawled_at,
        "sample_count": len(SAMPLES),
        "failure_count": len(failures),
        "pages": pages,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(args.out)
    print(f"pages={len(pages)} failures={len(failures)}")
    for page in pages:
        print(page["status"], page["url"], page.get("counts", page.get("error", "")))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
