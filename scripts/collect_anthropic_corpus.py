#!/usr/bin/env python3
"""Collect a dated index of first-party Claude.dev and Anthropic articles.

The collector uses official sitemaps and section indexes, follows canonical
links, and writes JSON plus a readable Markdown index. It deliberately stores
metadata and design-study observations only. It does not copy article bodies,
images, or brand assets.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import html
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree


USER_AGENT = "show-me-html-anthropic-corpus/1.0"
SOURCES = (
    {
        "name": "claude.dev",
        "sitemap": "https://claude.dev/sitemap.xml",
        "indexes": ("https://claude.dev/",),
        "allowed": ("/blog/",),
    },
    {
        "name": "anthropic.com",
        "sitemap": "https://www.anthropic.com/sitemap.xml",
        "indexes": (
            "https://www.anthropic.com/news",
            "https://www.anthropic.com/research",
            "https://www.anthropic.com/engineering",
        ),
        "allowed": ("/news/", "/research/", "/engineering/"),
    },
)
INDEX_PATHS = {
    "/news/announcements",
    "/news/features",
    "/news/partnerships",
    "/news/policy",
    "/news/product",
    "/news/safeguards",
    "/news/security",
    "/research/team/alignment",
    "/research/team/economics",
    "/research/team/frontier-red-team",
    "/research/team/interpretability",
    "/research/team/societal-impacts",
}


@dataclass
class Article:
    source: str
    url: str
    canonical: str
    title: str
    date: str
    lastmod: str
    section: str
    category: str
    article_type: str
    references: str
    status: str
    http_status: int | None
    error: str


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.meta: dict[str, str] = {}
        self.canonical = ""
        self.title: list[str] = []
        self.in_title = False
        self.in_script = False
        self.script_type = ""
        self.script_buffer: list[str] = []
        self.jsonld: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "a" and values.get("href"):
            self.links.append(values["href"] or "")
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            key = (
                values.get("property")
                or values.get("name")
                or values.get("itemprop")
                or ""
            ).lower()
            content = values.get("content")
            if key and content:
                self.meta[key] = content
        if tag == "link" and values.get("rel", "").lower() == "canonical":
            self.canonical = values.get("href") or ""
        if tag == "script":
            self.in_script = True
            self.script_type = (values.get("type") or "").lower()
            self.script_buffer = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.in_script:
            if self.script_type == "application/ld+json":
                self.jsonld.append("".join(self.script_buffer))
            self.in_script = False
            self.script_type = ""
            self.script_buffer = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title.append(data)
        if self.in_script:
            self.script_buffer.append(data)


def fetch(url: str, timeout: int = 20) -> tuple[int | None, str, str, bytes, str]:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, response.geturl(), response.headers.get_content_type(), response.read(), ""
    except Exception as exc:
        return None, url, "", b"", str(exc)


def normalize(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path or "/"
    if path != "/":
        path = path.rstrip("/")
    return urlunparse((parsed.scheme, parsed.netloc, path, "", "", ""))


def sitemap_entries(url: str) -> dict[str, str]:
    status, _, _, data, error = fetch(url)
    if status is None:
        raise RuntimeError(f"{url}: {error}")
    root = ElementTree.fromstring(data)
    namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    result: dict[str, str] = {}
    for node in root.findall(".//sm:url", namespace):
        loc = node.findtext("sm:loc", default="", namespaces=namespace)
        lastmod = node.findtext("sm:lastmod", default="", namespaces=namespace)
        if loc:
            result[normalize(loc)] = lastmod
    return result


def index_links(url: str) -> set[str]:
    status, final, content_type, data, error = fetch(url)
    if status is None or "html" not in content_type:
        print(f"index skipped {url}: {error or status}", file=sys.stderr)
        return set()
    parser = PageParser()
    parser.feed(data.decode("utf-8", "ignore"))
    result = set()
    for href in parser.links:
        absolute = normalize(urljoin(final, href))
        parsed = urlparse(absolute)
        if parsed.netloc in {"claude.dev", "www.anthropic.com"}:
            result.add(absolute)
    return result


def is_article(source: str, url: str) -> bool:
    path = urlparse(url).path.rstrip("/")
    if source == "claude.dev":
        return path.startswith("/blog/") and path.count("/") >= 2
    if path in {"/news", "/research", "/engineering"} or path in INDEX_PATHS:
        return False
    if path.startswith("/research/team/"):
        return False
    return path.startswith("/news/") or path.startswith("/research/")


def first_date(parser: PageParser, text: str) -> str:
    for key in (
        "article:published_time",
        "datepublished",
        "datecreated",
        "date",
        "article:modified_time",
    ):
        value = parser.meta.get(key, "")
        match = re.search(r"20\d{2}-\d{2}-\d{2}", value)
        if match:
            return match.group(0)
    for raw in parser.jsonld:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        objects = payload if isinstance(payload, list) else [payload]
        for obj in objects:
            if not isinstance(obj, dict):
                continue
            for key in ("datePublished", "dateCreated", "dateModified"):
                value = obj.get(key)
                if isinstance(value, str):
                    match = re.search(r"20\d{2}-\d{2}-\d{2}", value)
                    if match:
                        return match.group(0)
    match = re.search(r"20\d{2}[-/.]\d{1,2}[-/.]\d{1,2}", text)
    if match:
        return re.sub(r"[-/.]", "-", match.group(0))
    return ""


def classify(source: str, url: str, title: str, references: set[str]) -> tuple[str, str]:
    path = urlparse(url).path.lower()
    text = f"{title} {path}".lower()
    if source == "claude.dev":
        if any(word in text for word in ("agent", "harness", "review", "verification", "automation", "workflow")):
            return "team-practice", "claude.dev engineering"
        if any(word in text for word in ("model", "sonnet", "opus", "haiku", "fable", "mythos")):
            return "product-engineering", "claude.dev product"
        if any(word in text for word in ("tutorial", "getting started", "playbook", "skills")):
            return "tutorial/playbook", "claude.dev tutorial"
        return "engineering", "claude.dev engineering"
    if "engineering" in references:
        return "engineering", "Anthropic engineering"
    if any(word in text for word in ("safety", "safeguard", "security", "vulnerability", "risk", "policy", "alignment")):
        return "safety-policy", "Anthropic safety/policy"
    if "/research/" in path or any(word in text for word in ("research", "science", "economics", "interpretability", "evaluation", "capabilities")):
        return "research", "Anthropic research"
    if any(word in text for word in ("claude", "product", "launch", "partner", "announcement")):
        return "product-news", "Anthropic news"
    return "company-news", "Anthropic news"


def collect_article(source: str, url: str, lastmod: str, references: set[str]) -> Article:
    status, final, content_type, data, error = fetch(url)
    if status is None:
        return Article(source, url, "", "", "", lastmod, "", "", "", "; ".join(sorted(references)), "failed", None, error)
    text = data.decode("utf-8", "ignore")
    parser = PageParser()
    parser.feed(text)
    title = html.unescape(" ".join("".join(parser.title).split()))
    canonical = normalize(urljoin(final, parser.canonical)) if parser.canonical else normalize(final)
    path = urlparse(canonical).path
    section = "claude.dev" if source == "claude.dev" else path.split("/")[1]
    category = parser.meta.get("article:section") or parser.meta.get("category") or section
    article_type, label = classify(source, canonical, title, references)
    return Article(
        source,
        url,
        canonical,
        title,
        first_date(parser, text),
        lastmod,
        section,
        category,
        article_type,
        "; ".join(sorted(references | {label})),
        "redirected" if normalize(final) != normalize(url) else "200",
        status,
        "",
    )


def collect() -> tuple[dict, list[Article], dict[str, int]]:
    candidates: dict[tuple[str, str], dict[str, object]] = {}
    source_counts: dict[str, int] = {}
    for source in SOURCES:
        name = source["name"]
        sitemap = sitemap_entries(source["sitemap"])
        source_counts[f"{name} sitemap URLs"] = len(sitemap)
        for url, lastmod in sitemap.items():
            if is_article(name, url):
                candidates[(name, url)] = {"lastmod": lastmod, "references": {f"{name} sitemap"}}
        for index in source["indexes"]:
            links = index_links(index)
            source_counts[f"{index} discovered links"] = len(links)
            for url in links:
                if is_article(name, url):
                    item = candidates.setdefault((name, url), {"lastmod": "", "references": set()})
                    item["references"].add(index)
    rows: list[Article] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
        futures = [
            executor.submit(collect_article, source, url, item["lastmod"], item["references"])
            for (source, url), item in candidates.items()
        ]
        for future in concurrent.futures.as_completed(futures):
            rows.append(future.result())
    rows.sort(key=lambda row: (row.source, row.article_type, row.date, row.url), reverse=False)
    return {"generated_at": datetime.now().astimezone().isoformat(), "source_counts": source_counts}, rows, candidates


def markdown(summary: dict, rows: Iterable[Article]) -> str:
    rows = list(rows)
    from collections import Counter

    source_counts = Counter(row.source for row in rows)
    type_counts = Counter(row.article_type for row in rows)
    status_counts = Counter(row.status for row in rows)
    lines = [
        "# Anthropic 官方文章语料索引",
        "",
        f"- 采集时间：`{summary['generated_at']}`",
        "- 采集范围：`claude.dev` Blog 与 `www.anthropic.com` 的 News、Research、Engineering 入口及其 canonical 同域文章链接",
        "- 采集原则：只保存文章元数据、URL、类型和访问状态，不复制正文、图片、插画、品牌资产或专有字体",
        "",
        "## 采集统计",
        "",
        "| 项目 | 数量 |",
        "| --- | ---: |",
        f"| 文章总数 | {len(rows)} |",
    ]
    for source, count in sorted(source_counts.items()):
        lines.append(f"| {source} | {count} |")
    for article_type, count in sorted(type_counts.items()):
        lines.append(f"| 类型 · {article_type} | {count} |")
    for status, count in sorted(status_counts.items()):
        lines.append(f"| 访问状态 · {status} | {count} |")
    lines += [
        "",
        "## 设计研究结论",
        "",
        "### 多栏目重复出现的基础规律",
        "",
        "- 近黑墨色与象牙纸面构成主要中性底色，卡片和表格使用偏暖的燕麦表面与细线边框。",
        "- Anthropic Sans、Anthropic Serif 和 Anthropic Mono 分别承担界面、长文正文和标签/代码角色。项目使用公开替代栈，并保留同样的角色分层。",
        "- 页眉、分类、来源和辅助信息偏向小字号 sans/mono，文章标题与导语保持明显的层级差。",
        "- 文章页面大量使用留白、规则线、局部色面和可解释的内容分组，装饰层服从文章结构。",
        "- 互动控件使用清楚的边界和高对比状态，移动端扩大点击区域，页面保持可重排。",
        "",
        "### 文章类型差异",
        "",
        "- `claude.dev` 更偏工程实践、教程、Playbook 和 Claude Code 工作流，信息密度较高，代码和步骤占比更大。",
        "- Anthropic Engineering 文章使用工程解释、系统图和技术叙事，常与 Research 入口共享文章页面。",
        "- Research 文章更常出现研究图、数据和科学插画，颜色可以承担分类和图表语义。",
        "- News、Safety 和 Policy 文章强调公告、风险、时间与责任边界，不能直接套用工程文章的代码密度。",
        "",
        "### 本项目采用的边界",
        "",
        "- 共享底板统一采用上述中性底色、字体角色、细线和控件状态。",
        "- 文章内容、图表和特定栏目配色保留在报告内容层，不把单篇官方文章的插画或版式变成全局规则。",
        "- 历史归档 HTML 保留原样，新的 Claude Code 报告从原始 URL 和当前底板重新生成。",
        "",
        "## 文章清单",
        "",
        "| 来源 | 日期 | 类型 | 标题 | Canonical URL | 访问 | 参考入口 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        title = row.title.replace("|", "\\|") or "[TITLE MISSING]"
        lines.append(
            f"| {row.source} | {row.date or '[DATE MISSING]'} | {row.article_type} | {title} | "
            f"[{row.canonical or row.url}]({row.canonical or row.url}) | {row.status} | {row.references} |"
        )
    failed = [row for row in rows if row.status == "failed"]
    if failed:
        lines += ["", "## 访问失败", ""]
        for row in failed:
            lines.append(f"- `{row.url}` · {row.error}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Markdown output path")
    parser.add_argument("--json-output", type=Path, required=True, help="JSON output path")
    args = parser.parse_args()
    summary, rows, _ = collect()
    payload = {"summary": summary, "articles": [asdict(row) for row in rows]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(markdown(summary, rows), encoding="utf-8")
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"articles={len(rows)}")
    print(f"markdown={args.output.resolve()}")
    print(f"json={args.json_output.resolve()}")


if __name__ == "__main__":
    main()
