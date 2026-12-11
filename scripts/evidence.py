#!/usr/bin/env python3
"""Resolve Git evidence in a show-me-html draft using committed objects only."""
import argparse
import os
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from html import escape
from html.parser import HTMLParser
from pathlib import Path


class EvidenceError(ValueError):
    pass


# Git numbers lines by LF, including a final unterminated line.
def lines(text):
    return text.removesuffix('\n').split('\n') if text else []


LOCATION = re.compile(r'(.+):([0-9]+)(?:-([0-9]+))?\Z')
PRIVATE_FILE = re.compile(r'(?:\.env(?:\..*)?|id_(?:rsa|ed25519|ecdsa|dsa)|.*\.(?:pem|p12|pfx|key)|\.netrc|\.npmrc)', re.I)
PRIVATE_TEXT = re.compile(r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16})\b')


def check_path(path):
    parts = path.split('/')
    if (any(p in {'', '.', '..', '.git', '.ssh', '.aws', '.gnupg'} for p in parts)
            or re.search(r'[\x00-\x1f\x7f\\]', path) or re.match(r'^[A-Za-z]:', path)):
        raise EvidenceError(f'需要仓库根目录下的相对文件路径：{path!r}')
    if PRIVATE_FILE.fullmatch(parts[-1]):
        raise EvidenceError('该路径属于凭据文件，不能作为报告证据')


def publishable(text):
    if PRIVATE_TEXT.search(text):
        raise EvidenceError('证据含疑似凭据，已停止生成；请选择可分享的证据')


class Snapshot:
    def __init__(self, repo, revision, base):
        self.repo = repo
        self.repo = Path(os.fsdecode(self.git('rev-parse', '--show-toplevel').rstrip(b'\n')))
        self.commit = self.resolve(revision)
        self.base = self.resolve(base) if base is not None else None

    def git(self, *args):
        try:
            return subprocess.run(['git', '--no-replace-objects', '--literal-pathspecs', '-C', self.repo, *args],
                                  capture_output=True, check=True).stdout
        except subprocess.CalledProcessError as error:
            raise EvidenceError(error.stderr.decode(errors='replace').strip() or 'Git 命令执行失败') from error

    def resolve(self, rev):
        return self.git('rev-parse', '--verify', '--end-of-options', rev + '^{commit}').decode('ascii').strip()

    @lru_cache(maxsize=128)
    def blob(self, commit, path):
        check_path(path)
        record = self.git('ls-tree', '--full-tree', '-z', commit, '--', path)
        if not record:
            return None
        mode, kind, oid = record.partition(b'\t')[0].split()
        if kind != b'blob' or mode not in {b'100644', b'100755'}:
            raise EvidenceError(f'{path} 在 {commit[:12]} 中不是普通文件')
        return oid.decode('ascii')

    @lru_cache(maxsize=8)
    def file_lines(self, path):
        oid = self.blob(self.commit, path)
        if oid is None:
            raise EvidenceError(f'{path} 在 {self.commit[:12]} 中不存在')
        raw = self.git('cat-file', 'blob', oid)
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError as error:
            raise EvidenceError(f'{path} 不是 UTF-8 文本') from error
        if '\x00' in text:
            raise EvidenceError(f'{path} 含二进制内容')
        return lines(text.replace('\r\n', '\n'))

    def locate(self, value):
        match = LOCATION.fullmatch(value)
        if not match:
            raise EvidenceError(f'引用格式应为 path:行号 或 path:起始行-结束行：{value}')
        path, start, end = match.groups()
        start, end = int(start), int(end or start)
        content = self.file_lines(path)
        if not 1 <= start <= end <= len(content):
            raise EvidenceError(f'{value} 区间无效；{path} 共 {len(content)} 行')
        return start, content[start - 1:end]

    def excerpt(self, value):
        start, content = self.locate(value)
        publishable('\n'.join(content))
        markup = '\n'.join(f'<span data-line="{n}">{escape(line)}</span>'
                           for n, line in enumerate(content, start))
        return evidence_block(value, self.commit, markup, 'excerpt')

    def diff(self, path):
        if not self.base:
            raise EvidenceError('差异标记需要 --base 指定基线提交')
        old = self.blob(self.base, path)
        new = self.blob(self.commit, path)
        if old is None and new is None:
            raise EvidenceError(f'{path} 在两个提交中均不存在')
        raw = self.git(f'--attr-source={self.commit}', 'diff', '--no-color', '--no-ext-diff',
                       '--no-textconv', '--no-renames', '--full-index', '--src-prefix=a/',
                       '--dst-prefix=b/', '--unified=3', self.base, self.commit, '--', path)
        try:
            patch = raw.decode('utf-8').replace('\r\n', '\n')
        except UnicodeDecodeError as error:
            raise EvidenceError(f'{path} 的差异不是 UTF-8 文本') from error
        publishable(patch)
        label = f'{path} · {self.base} → {self.commit}'
        if not patch:
            return f'<p class="src smh-evidence-src">{escape(label)} · 无差异</p>'
        added = removed = 0
        in_hunk = False
        rendered = []
        for line in lines(patch):
            style = ''
            if line.startswith('@@ '):
                in_hunk = True
                style = 'hunk'
            elif in_hunk and line.startswith('+'):
                added += 1
                style = 'add'
            elif in_hunk and line.startswith('-'):
                removed += 1
                style = 'del'
            text = escape(line)
            tone = ' data-tone="cactus"' if style == 'add' else ''
            rendered.append(f'<span class="smh-diff-{style}"{tone}>{text}</span>' if style else text)
        summary = f'+{added} / −{removed}' if in_hunk else '文件变化，无文本差异块'
        return evidence_block(f'{path} · {summary}', f'{self.base} → {self.commit}', '\n'.join(rendered), 'diff')


def evidence_block(name, revision, markup, kind):
    wrap = ' data-wrap="on"' if kind == 'diff' else ''
    return (f'<figure class="smh-evidence"><figcaption class="src smh-evidence-src">'
            f'<span class="smh-evidence-name">{escape(name)}</span> '
            f'<span class="smh-evidence-rev">{escape(revision)}</span></figcaption>'
            f'<pre{wrap}><code class="smh-{kind}">{markup}</code></pre></figure>')


def looks_like_ref(value):
    match = LOCATION.fullmatch(value)
    if not match:
        return False
    path = match[1]
    return ('/' in path or '.' in path or path.isupper() or path in {'Makefile', 'Dockerfile'}) and '://' not in path


class Draft(HTMLParser):
    """Apply source offsets to the original HTML, leaving unrelated markup verbatim."""
    def __init__(self, source, snapshot):
        super().__init__(convert_charrefs=True)
        self.snapshot = snapshot
        self.source = source
        self.starts = [0] + [m.end() for m in re.finditer('\n', source)]
        self.in_doc = self.seen = False
        self.ignore = []
        self.citation = None
        self.edits = []
        self.errors = []
        self.counts = {'excerpt': 0, 'ref': 0, 'diff': 0, 'skip': 0}
        self.doc_end = None

    def source_position(self):
        line, col = self.getpos()
        return self.starts[line - 1] + col

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {'pre', 'script', 'style', 'template', 'textarea', 'svg', 'noscript'}:
            self.ignore.append(tag)
        if self.ignore:
            return
        if tag == 'main' and attrs.get('id') == 'doc':
            if self.seen:
                self.errors.append('重复的 main#doc')
            self.in_doc = self.seen = True
        if not self.in_doc:
            return
        if 'data-smh-snapshot' in attrs:
            self.errors.append('输入已是带快照的成品，请从原始草稿核对或生成')
        if tag == 'code':
            self.citation = (self.getpos()[0], attrs, [])

    def handle_data(self, data):
        if self.citation is not None and not self.ignore:
            self.citation[2].append(data)

    def handle_endtag(self, tag):
        if self.ignore:
            if tag == self.ignore[-1]:
                self.ignore.pop()
            return
        if not self.in_doc:
            return
        if tag == 'main':
            self.doc_end = self.source_position()
            self.in_doc = False
        if tag == 'code' and self.citation is not None:
            line, attrs, chunks = self.citation
            self.citation = None
            value = ''.join(chunks).strip()
            if 'data-smh-skip' in attrs:
                reason = (attrs['data-smh-skip'] or '').strip()
                if not reason or not LOCATION.fullmatch(value):
                    self.errors.append(f'L{line}：跳过核对需给出 path:行号 和具体原因')
                    return
                end = self.source.index('>', self.source_position()) + 1
                self.edits.append((end, end, f'<small>（未核对：{escape(reason)}）</small>'))
                self.counts['skip'] += 1
                print(f'L{line} 跳过 {value}：{reason}', file=sys.stderr)
            elif looks_like_ref(value) or 'data-smh-ref' in attrs:
                try:
                    self.snapshot.locate(value)
                    self.counts['ref'] += 1
                except EvidenceError as error:
                    self.errors.append(f'L{line}：{error}')

    def handle_comment(self, data):
        command = data.strip()
        if not command.startswith('smh:') or self.ignore:
            return
        line = self.getpos()[0]
        try:
            if not self.in_doc:
                raise EvidenceError('证据标记应放在 main#doc 中')
            fields = command.split(maxsplit=1)
            if len(fields) != 2 or fields[0] not in {'smh:excerpt', 'smh:diff'}:
                raise EvidenceError(f'未知或不完整的证据标记：{command}')
            action, arg = fields[0][4:], fields[1]
            html = self.snapshot.excerpt(arg) if action == 'excerpt' else self.snapshot.diff(arg)
            begin = self.source_position()
            self.edits.append((begin, self.source.index('-->', begin) + 3, html))
            self.counts[action] += 1
        except (EvidenceError, ValueError) as error:
            self.errors.append(f'L{line}：{error}')

    def render(self):
        self.feed(self.source)
        self.close()
        if self.doc_end is None:
            self.errors.append('需要完整的 <main id="doc">…</main>')
        if self.errors:
            raise EvidenceError('\n'.join(self.errors))
        if any(self.counts.values()):
            note = (f'<p class="src smh-evidence-src" data-smh-snapshot="{self.snapshot.commit}">Git 快照 {self.snapshot.commit} · '
                    f'已核对正文引用 {self.counts["ref"]} 处 · 跳过 {self.counts["skip"]} 处</p>\n')
            self.edits.append((self.doc_end, self.doc_end, note))
        chunks = []
        last = 0
        for start, end, html in self.edits:
            chunks.extend((self.source[last:start], html))
            last = end
        return ''.join(chunks) + self.source[last:]


def write_new(output, text):
    # Publish only a complete file. Concurrent builds cannot replace one another.
    fd, name = tempfile.mkstemp(dir=output.parent)
    try:
        with os.fdopen(fd, 'wb') as temp:
            temp.write(text.encode('utf-8'))
        os.link(name, output)
    finally:
        os.unlink(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('draft', type=Path, help='authored HTML draft containing main#doc')
    parser.add_argument('--repo', type=Path, default=Path.cwd(), help='source Git repository')
    parser.add_argument('--rev', default='HEAD', help='target commit or ref (default HEAD)')
    parser.add_argument('--base', help='base commit or ref for diff markers')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('-o', '--output', type=Path, help='new single-file HTML report')
    mode.add_argument('--check', action='store_true', help='validate the draft without writing a page')
    args = parser.parse_args()
    try:
        snapshot = Snapshot(args.repo, args.rev, args.base)
        draft = Draft(args.draft.read_bytes().decode('utf-8'), snapshot)
        page = draft.render()
        if args.output:
            write_new(args.output, page)
        print(f'{snapshot.commit}: '+', '.join(f'{k}={v}' for k,v in draft.counts.items()), file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f'evidence.py: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
