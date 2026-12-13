#!/usr/bin/env python3
"""Build the three example reports from the current skeleton and pinned Git data."""

import argparse
import re
import runpy
import subprocess
from datetime import date
from html import escape
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SKELETON = 'assets/skeleton.html'
BEFORE = '19743e2660d48cb532b84a2022910274d4177df0'
FIX = '155dfd58e0c599a02dba9e840c72bb18a44ac457'
HISTORY = '1d425ec25c9c4c7beba09f575dfa5af822ec0c05'


def git(*args):
    return subprocess.check_output(
        ['git', '--no-replace-objects', '-C', REPO, *args], encoding='utf-8'
    )


def render_page(skeleton, title, body, reading=None):
    reading_attr = f' data-reading="{reading}"' if reading else ''
    replacements = (
        (r'<title>.*?</title>', f'<title>{escape(title)}</title>'),
        (r'<span class="chrome-title">.*?</span>', f'<span class="chrome-title">{escape(title)}</span>'),
        (r'<main id="doc">.*?</main>', f'<main id="doc"{reading_attr}>\n{body.rstrip()}\n</main>'),
    )
    for pattern, replacement in replacements:
        skeleton, count = re.subn(pattern, lambda _: replacement, skeleton, flags=re.S)
        if count != 1:
            raise ValueError(f'{SKELETON}: expected one match for {pattern}, found {count}')
    return skeleton


def history_rows():
    log = git('log', '--topo-order', '--no-renames', '--format=@%H', '--numstat', HISTORY)
    commits = {}
    for line in log.splitlines():
        if line.startswith('@'):
            files = commits.setdefault(line[1:], [])
        elif line:
            added, deleted, path = line.split('\t', 2)
            files.append((path, added, deleted))
    rows = []
    for commit, files in commits.items():
        for path, added, deleted in sorted(files):
            rows.append((f'R{len(rows) + 1:03}', commit[:7], path, added, deleted))
    if len(rows) != 51:
        raise ValueError(f'{HISTORY[:7]}: expected 51 Git numstat rows, found {len(rows)}. Check for complete history.')
    return rows


def lookup_body():
    fields = ('记录号', '提交', '文件路径', '新增行数', '删除行数')
    headers = ''.join(f'<th scope="col">{field}</th>' for field in fields[:3])
    headers += ''.join(f'<th scope="col" class="num">{field}</th>' for field in fields[3:])
    rows = '\n'.join(
        f'<tr><td>{record}</td><td>{commit}</td><td>{escape(path)}</td>'
        f'<td class="num">{added}</td><td class="num">{deleted}</td></tr>'
        for record, commit, path, added, deleted in history_rows()
    )
    return f'''<section>
  <h1>Git 文件变更清单</h1>
  <p class="lede">截至 <code>{HISTORY[:7]}</code> 的 51 条文件变更。按记录号、提交或路径查找，点击列标题排序。</p>
  <div class="table-container" tabindex="0" role="region" aria-label="文件变更记录">
    <table class="table sortable" data-find-rows="excerpt" data-preview-rows="6">
      <thead><tr>{headers}</tr></thead>
      <tbody>
{rows}
      </tbody>
    </table>
  </div>
  <p class="reading-note">每行代表一次提交中的一个文件，同一文件可以重复出现。二进制文件的增删列保留 Git 输出的 <code>-</code>。<code>R001–R051</code> 按提交拓扑顺序、再按仓库相对路径排序编号，表格排序后仍可按编号查找。</p>
  <p class="reading-note">来源为 <code>git log --topo-order --no-renames --format=@%H --numstat {HISTORY}</code>，表内提交号取前 7 位。</p>
</section>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir', type=Path, help='directory for the three generated HTML files')
    args = parser.parse_args()

    skeleton = (REPO / SKELETON).read_text(encoding='utf-8')
    drafts = (
        ('table-fix-review.html', '折叠表格宽度与中文标签大小写评审', 'verify',
         (HERE / 'review.fragment.html').read_text(encoding='utf-8')),
        ('table-overflow-incident.html', '折叠表格右缘溢出复盘', 'explain',
         (HERE / 'incident.fragment.html').read_text(encoding='utf-8')),
        ('git-change-lookup.html', 'Git 文件变更清单', 'lookup', lookup_body()),
    )
    evidence = runpy.run_path(str(REPO / 'scripts/evidence.py'))
    snapshot = evidence['Snapshot'](REPO, FIX, BEFORE)
    pages = []
    for name, title, reading, body in drafts:
        page = render_page(skeleton, title, body, reading)
        if reading == 'verify':
            page = evidence['Draft'](page, snapshot).render()
        pages.append((name, page))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    stamp = date.today().isoformat()
    outputs = [(args.output_dir / f'{Path(name).stem}-{stamp}.html', page) for name, page in pages]
    if any(output.exists() for output, _ in outputs):
        parser.error('a report already exists; choose a new output directory')
    for output, page in outputs:
        with output.open('x', encoding='utf-8') as stream:
            stream.write(page)
        print(output.resolve())


if __name__ == '__main__':
    main()
