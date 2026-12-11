#!/usr/bin/env python3
"""Measure the same 390 px table fixture in both historical skeletons."""

import json
from pathlib import Path
import runpy
import shutil
import tempfile

from build_reports import BEFORE, FIX, REPO, SKELETON, git, render_page


FIXTURE = '''<section><h1>表格容器</h1>
<details open><summary>复现</summary>
<div id="probe" class="table-container"><table class="table"><tr><td>变更文件</td></tr></table></div>
</details></section>'''

MEASURE = '''(() => {
  const table = document.querySelector('#probe');
  const tableRight = table.getBoundingClientRect().right;
  const panelRight = table.parentElement.getBoundingClientRect().right;
  return {viewport: document.documentElement.clientWidth,
          tableRight, panelRight, difference: tableRight - panelRight};
})()'''


def main():
    shoot = runpy.run_path(str(REPO / 'scripts/shoot.py'))
    proc, profile, cdp = shoot['launch'](shoot['find_chrome']())
    try:
        cdp.call('Page.enable')
        cdp.call('Network.enable')
        cdp.call('Network.setBlockedURLs', urls=['http://*', 'https://*'])
        result = {'browser': cdp.call('Browser.getVersion')['product']}
        with tempfile.TemporaryDirectory(prefix='smh-overflow-') as directory:
            for commit in (BEFORE, FIX):
                page = Path(directory) / f'{commit[:7]}.html'
                skeleton = git('show', f'{commit}:{SKELETON}')
                page.write_text(render_page(skeleton, '历史复现', FIXTURE), encoding='utf-8')
                shoot['render'](cdp, page.as_uri(), 'light', 390, False, 1)
                result[commit[:7]] = cdp.eval(MEASURE)
    finally:
        try:
            cdp.call('Browser.close')
            proc.wait(timeout=5)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            shutil.rmtree(profile)

    print(json.dumps(result, indent=2))
    before, after = result[BEFORE[:7]], result[FIX[:7]]
    if before['viewport'] != 390 or after['viewport'] != 390:
        raise SystemExit('Expected a 390 px layout viewport in both revisions.')
    if not before['difference'] > 0 >= after['difference']:
        raise SystemExit('Expected right-edge overflow before the change only.')


if __name__ == '__main__':
    main()
