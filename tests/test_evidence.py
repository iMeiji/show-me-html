from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'evidence.py'


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.git('init', '-q')
        self.git('config', 'core.hooksPath', str(self.root / 'no-hooks'))
        self.git('config', 'core.autocrlf', 'false')
        (self.repo / 'src').mkdir()
        self.file = self.repo / 'src' / '样例 & test.txt'
        self.file.write_text('old\n', encoding='utf-8')
        (self.repo / 'deleted.txt').write_text('gone\n')
        self.base = self.commit('base')
        self.file.write_bytes('new\r\n<b>\r\n\r\n+++line'.encode())
        (self.repo / 'deleted.txt').unlink()
        (self.repo / 'added.txt').write_text('introduced\n')
        (self.repo / '.env').write_text('fixture only\n')
        (self.repo / 'link').symlink_to(self.file)
        self.target = self.commit('target')
        self.file.write_text('dirty working copy\n')
        self.output = self.root / 'page.html'

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args], text=True).strip()

    def commit(self, msg):
        self.git('add', '-A')
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                 '-c', 'commit.gpgSign=false', 'commit', '-qm', msg)
        return self.git('rev-parse', 'HEAD')

    def run_draft(self, body, *args):
        draft = self.root / 'draft.html'
        draft.write_text('<main id="doc">\n' + body + '\n</main>', encoding='utf-8')
        return subprocess.run([sys.executable, str(SCRIPT), str(draft), '--repo', str(self.repo),
                               '--rev', self.target, *args], capture_output=True, text=True)

    def test_read_committed_lines_and_report_checked_and_skipped(self):
        result = self.run_draft('''<p><code>src/样例 &amp; test.txt:2-4</code></p>
<!-- smh:excerpt src/样例 & test.txt:1-4 -->
<code data-smh-skip="另一仓库">other/missing:12</code>
<pre><code>src/missing:999</code></pre>
<template><code>src/absent.pl:5</code></template>''', '-o', str(self.output))
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.output.read_text()
        self.assertIn('<pre data-wrap="on"><code class="smh-excerpt">', page)
        self.assertIn('data-line="2">&lt;b&gt;</span>', page)
        self.assertIn('data-line="3"></span>', page)
        self.assertIn('data-line="4">+++line</span>', page)
        self.assertNotIn('dirty working copy', page)
        self.assertIn(self.target, page)
        self.assertIn('未核对：另一仓库', page)
        self.assertIn('ref=1', result.stderr)
        self.assertIn('skip=1', result.stderr)

    def test_git_diff_counts_added_deleted_and_literal_content(self):
        # A later local attribute change must not turn a historical text patch into a binary summary.
        (self.repo / '.gitattributes').write_text('*.txt -diff\n')
        result = self.run_draft('''<!-- smh:diff src/样例 & test.txt -->
<!-- smh:diff deleted.txt -->
<!-- smh:diff added.txt -->''', '--base', self.base, '-o', str(self.output))
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.output.read_text()
        for expected in ('@@ -1 +1,4 @@', '+4 / −1', '+0 / −1', '+1 / −0', self.base, self.target,
                         '++++line</span>', '&lt;b&gt;', 'No newline at end of file'):
            self.assertIn(expected, page)
        self.assertNotIn('dirty working copy', page)

    def test_invalid_evidence_is_reported_together_without_publish(self):
        result = self.run_draft('''<code>src/样例 &amp; test.txt:5</code>
<code>src/样例 &amp; test.txt:3-1</code>
<code>unknown/x:7</code>
<!-- smh:excerpt .env:1 -->
<!-- smh:excerpt link:1 -->
<!-- smh:diff added.txt -->''', '-o', str(self.output))
        self.assertNotEqual(result.returncode, 0)
        for line in range(2, 8):
            self.assertIn(f'L{line}：', result.stderr)
        self.assertFalse(self.output.exists())

    def test_no_clobber_and_check_only(self):
        self.output.write_bytes(b'previous report')
        result = self.run_draft('<!-- smh:excerpt added.txt:1 -->', '-o', str(self.output))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), b'previous report')
        result = self.run_draft('<!-- smh:diff added.txt -->', '--base', self.target, '--check')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list(self.root.glob('*.html'))), 2)

    def test_literal_paths_and_private_material_in_deleted_lines(self):
        (self.repo / 'src' / '[v1].md').write_text('specific file\n')
        (self.repo / 'cert.txt').write_text('-----BEGIN PRIVATE KEY-----\nfixture only\n')
        prior = self.commit('add fixtures')
        (self.repo / 'cert.txt').unlink()
        self.target = self.commit('remove fixture')
        result = self.run_draft('<!-- smh:excerpt src/[v1].md:1 -->', '--check')
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_draft('<!-- smh:diff cert.txt -->', '--base', prior, '--check')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('疑似凭据', result.stderr)
        self.assertNotIn('BEGIN PRIVATE KEY', result.stderr)

    def test_compiled_report_cannot_be_restamped(self):
        result = self.run_draft('<code>added.txt:1</code>', '-o', str(self.output))
        self.assertEqual(result.returncode, 0, result.stderr)
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.output), '--repo', str(self.repo),
                                 '--rev', self.base, '--check'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('原始草稿', result.stderr)


if __name__ == '__main__':
    unittest.main()
