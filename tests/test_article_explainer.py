"""Offline checks for the archived Claude Code explainer or a newly generated candidate."""
import os
import re
import runpy
import shutil
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHOT = runpy.run_path(str(ROOT / 'scripts/shoot.py'))
BASELINE = ROOT / 'examples/claude-code-review/claude-code-review-2026-12-13-2.html'
SOURCE = 'https://claude.dev/blog/solving-code-review-at-anthropic/'


class ArticleExplainerTest(unittest.TestCase):
    def test_source_and_review_results(self):
        page = Path(os.environ.get('SMH_REVIEW_PAGE', BASELINE)).resolve(strict=True)
        self.assertTrue(page.is_file(), page)
        try:
            chrome = SHOT['find_chrome']()
        except SystemExit as error:
            if 'SMH_REVIEW_PAGE' in os.environ:
                self.fail(str(error))
            self.skipTest(str(error))
        proc, profile, cdp = SHOT['launch'](chrome)
        self.addCleanup(shutil.rmtree, profile, True)
        self.addCleanup(proc.wait, 10)
        self.addCleanup(cdp.ws.sock.close)
        self.addCleanup(cdp.call, 'Browser.close')
        cdp.call('Page.enable')
        cdp.call('Network.enable')
        cdp.call('Network.setBlockedURLs', urls=['http://*', 'https://*'])
        for width in (1440, 390):
            with self.subTest(page=page.name, width=width):
                SHOT['render'](cdp, page.as_uri(), 'light', width, False, 1)
                self.assertLessEqual(cdp.eval('document.documentElement.scrollWidth'), width)
                # The archived page draws its own boxes. New pages use the shared flow component.
                shared = cdp.eval("!!document.querySelector('#review-path .flow-path')")
                group, step = ('.flow-together > ol', '.flow-path > li') if shared else ('.join', '.hop')
                self.assertEqual(cdp.eval(f"getComputedStyle(document.querySelector('#review-path {group}')).display"), 'grid')
                self.assertEqual(cdp.eval("document.querySelectorAll('#review-path :is(.hop, .flow-path li:not(.flow-together))').length"), 7)
                self.assertGreater(cdp.eval(f"document.querySelector('#review-path {step}').offsetHeight"), 0)
                self.assertEqual(cdp.eval("getComputedStyle(document.querySelector('#pilot .export-state')).display"), 'none')
                self.assertNotIn('- [ ]', cdp.eval("document.querySelector('main').innerText"))
                if shared:
                    SHOT['render'](cdp, page.as_uri(), 'dark', width, False, 1)
                    fill = "getComputedStyle(document.querySelector('#review-path .flow-path > {}'), '::before').backgroundColor"
                    self.assertNotEqual(cdp.eval(fill.format('.flow-gate')), cdp.eval(fill.format('li:first-child')))
                links = cdp.eval("Array.from(document.querySelectorAll('main a[href]'), a => a.href.split('#')[0])")
                self.assertIn(SOURCE, links)
                # Check the rendered evidence and export, not text hidden in scripts or metadata.
                md = cdp.eval('window.showMeMarkdown()')
                self.assertIn(SOURCE, md)
                for view, text in [('page', cdp.eval("document.querySelector('main').innerText")), ('Markdown', md)]:
                    with self.subTest(view=view):
                        numbers = re.findall(r'\d+(?:\.\d+)?%?', re.sub(r'\s+%', '%', text.replace('％', '%')))
                        for value in ('40%', '65%', '78%', '8.9%', '1.5%', '2.08', '1.32'):
                            self.assertIn(value, numbers, f'{view}: missing {value}')
