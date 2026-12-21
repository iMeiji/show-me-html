#!/usr/bin/env python3
"""Exercise the required interactive checks against rebuilt external samples."""

import argparse
import runpy
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHOT = runpy.run_path(str(ROOT / "scripts/shoot.py"))


def check(value, message):
    if not value:
        raise AssertionError(message)


def open_page(cdp, proc, profile, page, width):
    cdp.call("Page.enable")
    cdp.call("Runtime.enable")
    SHOT["render"](cdp, page.as_uri(), "light", width, False, 1)


def verify_claude(page):
    proc, profile, cdp = SHOT["launch"](SHOT["find_chrome"]())
    try:
        open_page(cdp, proc, profile, page, 390)
        cdp.eval("document.querySelector('#pilot input').click()")
        markdown = cdp.eval("window.showMeMarkdown()")
        check("- [x]" in markdown, "Claude Markdown did not contain the checked item")
        cdp.eval("document.querySelector('[data-theme-set=dark]').click()")
        cdp.eval("document.querySelector('#layers details summary').click()")
        before = cdp.eval("({dark:document.documentElement.classList.contains('dark'), checked:document.querySelector('#pilot input').checked, open:document.querySelector('#layers details').open})")
        cdp.call("Page.printToPDF", printBackground=True)
        after = cdp.eval("({dark:document.documentElement.classList.contains('dark'), checked:document.querySelector('#pilot input').checked, open:document.querySelector('#layers details').open})")
        check(before == after, "Claude state changed across print")
        print("claude", {"markdown_checked": True, "print_state_restored": True, "state": after})
    finally:
        try:
            cdp.call("Browser.close")
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def verify_anr(page):
    proc, profile, cdp = SHOT["launch"](SHOT["find_chrome"]())
    try:
        open_page(cdp, proc, profile, page, 390)
        check(
            cdp.eval("!Array.from(document.querySelectorAll('main figcaption')).some(node => node.parentElement?.tagName !== 'FIGURE')"),
            "ANR has a figcaption outside a figure",
        )
        SHOT["render"](cdp, page.as_uri(), "light", 1440, False, 1)
        check(
            cdp.eval("Array.from(document.querySelectorAll('main pre')).every(pre => pre.clientHeight >= Math.max(pre.scrollHeight - 2, pre.scrollHeight * .9))"),
            "ANR desktop pre is clipped or internally scrolled",
        )
        SHOT["render"](cdp, page.as_uri(), "light", 390, False, 1)
        cdp.eval("document.querySelector('#anr-tab-table').click()")
        check(cdp.eval("document.querySelector('#anr-tab-table').getAttribute('aria-selected')") == "true", "ANR tab did not activate")
        field = "document.querySelector('#controls .row-search input')"
        cdp.eval(f"{field}.value='A-06'; {field}.dispatchEvent(new Event('input',{{bubbles:true}}))")
        visible = cdp.eval("Array.from(document.querySelector('#controls table[data-find-rows]').tBodies[0].rows).filter(r => !r.hasAttribute('data-find-miss')).length")
        check(visible == 1, f"ANR search returned {visible} rows")
        cdp.eval("document.querySelector('#controls table[data-find-rows].sortable th').click()")
        check(cdp.eval("document.querySelector('#controls table[data-find-rows].sortable th').hasAttribute('aria-sort')"), "ANR sort did not set aria-sort")
        cdp.eval("document.querySelector('#controls .row-search button').click()")
        check(cdp.eval(f"{field}.value") == "", "ANR search clear did not clear")
        cdp.eval("document.querySelector('[popovertarget=anr-filter-menu]').click()")
        check(cdp.eval("document.querySelector('#anr-filter-menu').matches(':popover-open')"), "ANR popover did not open")
        cdp.eval("let r=document.querySelector('#controls input[type=range]'); r.value='82'; r.dispatchEvent(new Event('input',{bubbles:true}))")
        check(cdp.eval("document.querySelector('#controls input[type=range]').value") == "82", "ANR range did not update")
        print("anr", {"tabs": True, "search": True, "sort": True, "clear": True, "popover": True, "range": True})
    finally:
        try:
            cdp.call("Browser.close")
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("claude", type=Path)
    parser.add_argument("anr", type=Path)
    args = parser.parse_args()
    verify_claude(args.claude.resolve())
    verify_anr(args.anr.resolve())


if __name__ == "__main__":
    main()
