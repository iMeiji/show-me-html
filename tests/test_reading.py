"""Reader tasks against the shipped template (offline Chrome, no Python dependencies)."""
import base64
import html
import re
import subprocess
import sys
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHOT = runpy.run_path(str(ROOT / 'scripts/shoot.py'))


class ReadingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            chrome = SHOT['find_chrome']()
        except SystemExit as error:
            raise unittest.SkipTest(str(error))
        proc, profile, cls.cdp = SHOT['launch'](chrome)
        cls.addClassCleanup(shutil.rmtree, profile, True)
        cls.addClassCleanup(proc.wait, 10)
        cls.addClassCleanup(cls.cdp.call, 'Browser.close')
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.page = Path(temp.name) / 'reader.html'
        rows = ''.join(f'<tr><td>R{i:03}</td><td>路径/{i}.txt</td></tr>' for i in range(1, 52))
        doc = ('<main id="doc" data-reading="lookup"><section><h1>文件清单</h1></section>'
               '<section><h2 id="记录">记录</h2><div class="table-container"><table class="table sortable" '
               'data-find-rows><thead><tr><th>记录</th><th>文件</th></tr></thead>'
               f'<tbody>{rows}</tbody></table></div></section><section><h2>来源</h2>'
               '<details data-long-details><summary>核对原文</summary><figure class="smh-evidence">'
               '<figcaption class="src smh-evidence-src"><span>File.Name</span> <span>revision</span></figcaption>'
               f'<pre><code class="smh-excerpt">{html.escape("  line 1")}\n\n`````\n</code></pre>'
               '</figure></details></section></main>')
        base = (ROOT / 'assets/skeleton.html').read_text()
        cls.page.write_text(re.sub(r'<main id="doc">.*?</main>', lambda _: doc, base, count=1, flags=re.S))
        cls.cdp.call('Page.enable'); cls.cdp.call('Network.enable')
        cls.cdp.call('Network.setBlockedURLs', urls=['http://*', 'https://*'])

    def render(self, width, theme='light'):
        SHOT['render'](self.cdp, self.page.as_uri(), theme, width, False, 1)

    def render_workbench(self):
        page = self.page.with_name("workbench.html")
        skeleton = (ROOT / 'assets/skeleton.html').read_text()
        board = '<div class="smh-board">' + '<section class="lane">A</section>' * 6 + '</div>'
        page.write_text(re.sub(r'<main id="doc">.*?</main>', '<main id="doc">' + board + '</main>',
                               skeleton.replace('<body>', '<body data-recipe="workbench">'), flags=re.S))
        SHOT['render'](self.cdp, page.as_uri(), 'light', 1440, False, 1)

    def test_workbench_print_layout(self):
        self.render_workbench()
        ev = self.cdp.eval
        self.cdp.call('Emulation.setEmulatedMedia', media='print')
        try:
            self.assertEqual(ev("new Set(Array.from(document.querySelectorAll('.lane'), n => n.offsetLeft)).size"), 2)
            self.assertEqual(ev("getComputedStyle(document.querySelector('main')).paddingBlock"), "0px")
        finally:
            self.cdp.call('Emulation.setEmulatedMedia', media='screen')

    def test_table_search_after_section_replacement(self):
        self.render_workbench()
        ev = self.cdp.eval
        ev("""const region = document.querySelector('#doc');
            function replaceTable(names) {
              region.innerHTML = '<div class="table-container"><table data-find-rows><tbody>' +
                names.map(name => '<tr><td>' + name + '</td></tr>').join('') + '</tbody></table></div>';
              showMeTables(region);
            }
            replaceTable(['A', 'B']);
            region.querySelector('input').focus()""")
        self.cdp.call('Input.insertText', text='A')
        ev("replaceTable(['C', 'D']); region.querySelector('input').focus()")
        self.cdp.call('Input.insertText', text='D')
        self.assertEqual(ev("region.querySelectorAll('.row-finder').length"), 1)
        self.assertEqual(ev("Array.from(region.querySelectorAll('tr')).filter(r => r.offsetHeight).map(r => r.innerText)"), ['D'])
        self.assertIn('1 / 2', ev("region.querySelector('output').textContent"))

    def test_dynamic_workbench(self):
        self.render_workbench()
        ev = self.cdp.eval
        ev("""const doc = document.querySelector('#doc');
            doc.innerHTML += '<table class="table sortable" data-find-rows><thead><tr><th>Name</th></tr></thead>' +
              '<tbody><tr><td>B</td></tr><tr><td>A</td></tr></tbody></table>';
            showMeTables(doc); showMeTables(doc);""")
        self.assertEqual(ev("new Set(Array.from(doc.querySelectorAll('.lane'), n => n.offsetTop)).size"), 1)
        self.assertEqual(ev("doc.querySelectorAll('.row-finder').length"), 1)
        ev("doc.querySelector('th').click()")
        self.assertEqual(ev("doc.querySelector('td').textContent"), "A")
        ev("doc.querySelector('input').focus()")
        self.cdp.call('Input.insertText', text='B')
        self.assertEqual(ev("doc.querySelector('[data-find-miss]').textContent"), "A")
        self.cdp.call('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=False)
        self.assertEqual(ev("new Set(Array.from(doc.querySelectorAll('.lane'), n => n.offsetTop)).size"), 6)

    def test_lookup_print_and_export(self):
        self.render(390)
        ev = self.cdp.eval
        ev("const find = document.querySelector('.row-finder input'); find.focus()")
        self.cdp.call('Input.insertText', text='r051')
        visible = "Array.from(document.querySelectorAll('tbody tr')).filter(r=>r.getBoundingClientRect().height>0).map(r=>r.cells[0].textContent)"
        self.assertEqual(ev(visible), ['R051'])
        md = ev('showMeMarkdown()')
        self.assertEqual(re.findall(r'R\d{3}', md), [f'R{i:03}' for i in range(1, 52)])
        self.assertIn('File.Name revision', md)
        self.assertIn('``````\n  line 1\n\n`````\n\n``````', md)
        self.assertNotIn('查找记录', md)
        self.cdp.call('Emulation.setEmulatedMedia', media='print')
        self.assertEqual(len(ev(visible)), 51)
        self.assertFalse(ev("!!document.querySelector('.row-finder').offsetHeight"))
        self.cdp.call('Emulation.setEmulatedMedia', media='screen')
        self.assertEqual(ev(visible), ['R051'])
        ev("find.value='absent'; find.dispatchEvent(new Event('input'))")
        self.assertIn('没有匹配', ev("document.querySelector('.row-finder output').textContent"))

    def test_lookup_excerpt_and_clear_are_local_to_one_table(self):
        table = ('<div class="table-container"><table class="table sortable" data-find-rows="excerpt">'
                 '<thead><tr><th>记录</th><th>数量</th></tr></thead>'
                 '<tbody><tr><td>R001</td><td>10</td></tr><tr><td>R002</td><td>2</td></tr></tbody></table></div>')
        page = self.panel_page(table + table.replace('="excerpt"', '').replace('R00', 'B00'))
        for width in (390, 1440):
            SHOT['render'](self.cdp, page.as_uri(), 'light', width, False, 1)
            ev = self.cdp.eval
            ev("""const input=document.querySelector('.row-search input'), choice=document.querySelector('.row-finder [type=checkbox]');
                const search=q=>{input.value=q;input.dispatchEvent(new Event('input'))};
                document.querySelector('th:last-child').click();search('R002')""")
            self.assertEqual(ev("document.querySelectorAll('.row-finder [type=checkbox]').length"), 1)
            self.assertEqual(re.findall(r'R\d{3}', ev('showMeMarkdown()')), ['R002', 'R001'])
            ev('choice.click()')
            md = ev('showMeMarkdown()')
            self.assertIn('查询“R002” · 1 / 2 条', md)
            self.assertNotIn('R001', md)
            self.assertIn('B001', md)
            self.assertNotIn('仅交付匹配行', md)
            self.cdp.call('Emulation.setEmulatedMedia', media='print')
            self.assertEqual(ev("Array.from(document.querySelectorAll('tbody tr')).filter(r=>r.offsetHeight).map(r=>r.cells[0].textContent)"),
                             ['R002', 'B001', 'B002'])
            self.cdp.call('Emulation.setEmulatedMedia', media='screen')
            ev("search('absent')")
            self.assertIn('0 / 2 条', ev('showMeMarkdown()'))
            self.assertNotIn('R002', ev('showMeMarkdown()'))
            ev("document.querySelector('.row-search button').click()")
            self.assertTrue(ev("!choice.checked && !input.value && document.activeElement===input"))
            self.assertNotIn('筛选摘录', ev('showMeMarkdown()'))
            self.assertIn('R001', ev('showMeMarkdown()'))

    def test_long_table_preview_follows_search_and_sort_without_truncating_exports(self):
        rows = ''.join(f'<tr><td>R{i:02}</td><td>{i}</td></tr>' for i in range(51))
        table = ('<div class="table-container"><table class="table sortable" data-find-rows="excerpt" '
                 'data-preview-rows="6"><thead><tr><th>编号</th><th>数量</th></tr></thead>'
                 f'<tbody>{rows}</tbody></table></div>')
        page = self.panel_page(table + '<details open><summary>来源</summary>' +
                               table.replace('data-preview-rows="6"', 'data-preview-rows="51"') + '</details>')
        ev = self.cdp.eval
        for width in (390, 1440):
            SHOT['render'](self.cdp, page.as_uri(), 'light', width, False, 1)
            ev("""const toggle=document.querySelector('.row-toggle'), field=document.querySelector('.row-search input');
                const view=()=>[...document.querySelector('tbody').rows].filter(r=>r.offsetHeight).map(r=>r.cells[0].textContent);
                const search=q=>{field.value=q;field.dispatchEvent(new Event('input'))};
                const box=s=>document.querySelector(s).getBoundingClientRect()""")
            self.assertEqual(ev('view()'), ['R00', 'R01', 'R02', 'R03', 'R04', 'R05'])
            self.assertEqual(ev("document.querySelectorAll('.row-toggle').length"), 1)
            self.assertEqual(ev("box('details .table-container').width"), ev("box('details').width"))
            self.assertEqual(ev("box('details .table-container').x"), ev("box('details').x"))
            ev("const col=document.querySelector('th:last-child');col.click();col.click()")
            self.assertEqual(ev("view()"), ['R50', 'R49', 'R48', 'R47', 'R46', 'R45'])
            ev("search('R01')")
            self.assertEqual(ev("view()"), ['R01'])
            self.assertTrue(ev("toggle.hidden"))
            ev("search('R1');document.querySelector('.row-finder [type=checkbox]').click()")
            self.assertEqual(len(ev("view()")), 6)
            self.assertEqual(ev("showMeMarkdown().match(/R1[0-9]/g).length"), 20)
            self.cdp.call('Emulation.setEmulatedMedia', media='print')
            self.assertEqual(len(ev("view()")), 10)
            self.assertEqual(ev("toggle.offsetHeight"), 0)
            self.cdp.call('Emulation.setEmulatedMedia', media='screen')
            ev("search('');toggle.focus();toggle.click();document.querySelector('tbody').rows[25].scrollIntoView({block:'center',behavior:'instant'})")
            self.assertEqual(len(ev("view()")), 51)
            self.assertTrue(ev("toggle.getBoundingClientRect().bottom===innerHeight"))
            ev("toggle.click()")
            self.assertTrue(ev("document.activeElement===toggle && toggle.getBoundingClientRect().top>=box('.page-chrome').bottom"))
            self.assertEqual(len(ev("view()")), 6)
            self.assertEqual(ev("showMeMarkdown().match(/R[0-9]{2}/g).length"), 102)
            self.assertNotIn('展开全部', ev('showMeMarkdown()'))

    def test_code_toolbar_and_clipboard_refusal(self):
        code = "first line " * 12 + "\nlast line"
        page = self.panel_page(f'<pre><code>{code}</code></pre>')
        for width in (320, 1440):
            SHOT['render'](self.cdp, page.as_uri(), 'dark', width, False, 1)
            ev = self.cdp.eval
            ev("""const bar=document.querySelector('.code-tools'), source=document.querySelector('pre > code');
                navigator.clipboard.writeText=async()=>{throw new Error('denied')};document.execCommand=()=>false""")
            self.assertLessEqual(ev('bar.getBoundingClientRect().bottom'), ev('source.getBoundingClientRect().top'))
            self.assertLessEqual(ev('document.documentElement.scrollWidth'), width)
            ev('bar.firstElementChild.click()')
            self.assertTrue(ev("source.scrollWidth===source.clientWidth && bar.firstElementChild.ariaPressed==='true'"))
            for selector, expected in (('.code-tools button:last-child', code), ('[data-copy-md]', ev('showMeMarkdown()'))):
                ev(f'document.querySelector("{selector}").click()')
                self.assertEqual(ev("""(()=>{const a=document.querySelector('dialog[open] textarea');
                    return a.value.slice(a.selectionStart,a.selectionEnd)})()"""), expected)
                self.assertNotIn('已复制', ev('bar.textContent'))
                self.assertEqual(ev("document.querySelector('[data-copy-md]').ariaLabel"), '复制为 Markdown')
                ev("document.querySelector('dialog[open] button').click()")
            self.assertNotIn('换行', ev('showMeMarkdown()'))

    def test_controls_keep_the_reading_measure_and_touch_targets(self):
        for width, left, measure in ((320, 16, 288), (390, 16, 358), (1366, 78, 1088), (1440, 64, 1088)):
            self.render(width)
            ev = self.cdp.eval
            self.assertEqual(ev("const docBox=document.querySelector('#doc').getBoundingClientRect();[docBox.x,docBox.width]"),
                             [left, measure])
            self.assertEqual(ev("['.page-chrome','.theme-switch','.row-search input'].map(s=>document.querySelector(s).offsetHeight)"),
                             [55, 34, 38])
            if width >= 1366:
                self.assertGreaterEqual(ev("document.querySelector('.toc').getBoundingClientRect().x"), left + measure)
            else:
                self.assertTrue(ev("Array.from(document.querySelectorAll('.chrome-actions button,.toc-jump')).every(b=>b.offsetWidth>=44 && b.offsetHeight>=44)"))
            try:
                ev("document.querySelector('[data-theme-set=dark]').click()")
                self.assertEqual(ev("document.querySelector('.theme-switch [aria-pressed=true]').dataset.themeSet"), 'dark')
                self.assertEqual(ev("getComputedStyle(document.body).backgroundColor"), 'rgb(20, 20, 19)')
            finally:
                ev("document.querySelector('[data-theme-set=system]').click()")

    def test_header_keeps_the_same_theme_faces_across_input_sizes(self):
        for width, touch in ((1440, False), (390, False), (1366, True)):
            with self.subTest(width=width, touch=touch):
                self.cdp.call('Emulation.setTouchEmulationEnabled', enabled=touch)
                try:
                    self.render(width)
                    ev = self.cdp.eval
                    self.assertEqual(ev("""Array.from(document.querySelectorAll('.theme-switch button'), b => {
                        const face = getComputedStyle(b, '::before');
                        const icon = b.querySelector('svg');
                        return [face.width, face.height, icon.clientWidth, icon.clientHeight];
                    })"""), [['28px', '28px', 16, 16]] * 3)
                    self.assertEqual(ev("""(() => {
                        const group = document.querySelector('.theme-switch').getBoundingClientRect();
                        const centers = Array.from(document.querySelectorAll('.theme-switch svg'), icon => {
                            const r = icon.getBoundingClientRect();
                            const x = r.left + r.width / 2, y = r.top + r.height / 2;
                            const hits = dx => document.elementFromPoint(x + dx, y).closest('button') === icon.closest('button');
                            if (![-13, 0, 13].every(hits)) return null;
                            return Math.round(x - group.left);
                        });
                        return [group.width, ...centers];
                    })()"""), [94, 17, 47, 77])
                    self.assertEqual(ev("getComputedStyle(document.querySelector('.chrome-title'), '::before').content"), 'none')
                finally:
                    self.cdp.call('Emulation.setTouchEmulationEnabled', enabled=False)

    def test_touch_toolbar_keeps_a_long_title_clear_of_compact_controls(self):
        self.cdp.call('Emulation.setTouchEmulationEnabled', enabled=True)
        try:
            self.render(1366)
            ev = self.cdp.eval
            ev("const title=document.querySelector('.chrome-title');title.textContent='长报告标题'.repeat(30)")
            self.assertTrue(ev("document.body.matches('.toc-side.toc-compact')"))
            self.assertLess(ev("title.getBoundingClientRect().right"),
                            ev("document.querySelector('.chrome-actions button').getBoundingClientRect().left"))
        finally:
            self.cdp.call('Emulation.setTouchEmulationEnabled', enabled=False)

    def test_range_fill_follows_form_reset(self):
        page = self.panel_page('<form><input type="range" min="1" max="5" value="2"></form>')
        SHOT['render'](self.cdp, page.as_uri(), 'light', 390, False, 1)
        ev = self.cdp.eval
        ev("const slider=document.querySelector('input[type=range]'); slider.value=4; "
           "slider.dispatchEvent(new Event('input',{bubbles:true}))")
        self.assertEqual(ev("slider.style.getPropertyValue('--slider-value')"), '75%')
        ev("slider.form.reset(); new Promise(r=>requestAnimationFrame(r))")
        self.assertEqual(ev("[slider.value,slider.style.getPropertyValue('--slider-value')]"), ['2', '25%'])

    def test_menu_keyboard_and_focus_return(self):
        page = self.panel_page("""<div class="dropdown-menu">
            <button id="trigger" popovertarget="actions">操作</button>
            <div id="actions" role="menu" popover>
              <button role="menuitem">查阅</button><button role="menuitem" disabled>发布</button>
              <button role="menuitem">复制</button>
            </div></div>""")
        SHOT['render'](self.cdp, page.as_uri(), 'light', 390, False, 1)
        ev = self.cdp.eval
        ev("const trigger=document.querySelector('#trigger'); trigger.focus(); trigger.click(); "
           "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        self.assertEqual(ev('document.activeElement.textContent'), '查阅')
        for key, code, label in (('ArrowUp', 38, '复制'), ('ArrowDown', 40, '查阅'), ('Escape', 27, '操作')):
            for kind in ('keyDown', 'keyUp'):
                self.cdp.call('Input.dispatchKeyEvent', type=kind, key=key, code=key, windowsVirtualKeyCode=code)
            self.assertEqual(ev('document.activeElement.textContent'), label)
        self.assertFalse(ev("!!document.querySelector(':popover-open')"))

    def test_tabs_keyboard_and_export(self):
        page = self.panel_page("""<div class="tabs"><div role="tablist">
            <button role="tab" aria-controls="a" aria-selected="true">当前</button>
            <button role="tab" aria-controls="b">历史</button></div>
            <section role="tabpanel" id="a"><p>当前记录</p></section>
            <section role="tabpanel" id="b"><p>历史记录</p></section></div>""")
        SHOT['render'](self.cdp, page.as_uri(), 'light', 390, False, 1)
        ev = self.cdp.eval
        ev("const tabs=document.querySelectorAll('[role=tab]');tabs[0].focus()")
        before = ev('showMeMarkdown()')
        self.assertIn('当前记录', before)
        self.assertIn('历史记录', before)
        self.cdp.call('Input.dispatchKeyEvent', type='keyDown', key='ArrowRight', code='ArrowRight', windowsVirtualKeyCode=39)
        self.assertTrue(ev("document.activeElement===tabs[1] && tabs[1].ariaSelected==='true' && !document.querySelector('#a').offsetWidth"))
        self.assertEqual(ev('showMeMarkdown()'), before)
        self.cdp.call('Emulation.setEmulatedMedia', media='print')
        self.assertTrue(ev("Array.from(document.querySelectorAll('[role=tabpanel]')).every(p=>p.offsetHeight)"))

    def test_missing_tab_panel_does_not_disable_other_controls(self):
        page = self.panel_page("""<div class="tabs"><div role="tablist">
            <button role="tab" aria-controls="missing">未生成的面板</button></div></div>
            <pre><code>行号 17</code></pre>""")
        SHOT['render'](self.cdp, page.as_uri(), 'light', 390, False, 1)
        self.assertTrue(self.cdp.eval("!!document.querySelector('.code-tools')"))
        self.assertIn('行号 17', self.cdp.eval('showMeMarkdown()'))

    def test_real_pdf_keeps_long_token_and_rightmost_cell(self):
        if not shutil.which('pdftotext') and sys.platform != 'darwin':
            self.skipTest('PDF text readback requires pdftotext or macOS PDFKit')
        self.render(390)
        ev = self.cdp.eval
        ev("const row=document.querySelector('tbody tr:last-child'); row.cells[1].textContent='x'.repeat(250)+'ENDCOL'; row.insertCell().textContent='LASTFIELD'; document.querySelector('.row-finder input').focus()")
        self.cdp.call('Input.insertText', text='R051')
        pdf = self.page.with_suffix('.pdf')
        pdf.write_bytes(base64.b64decode(self.cdp.call('Page.printToPDF', preferCSSPageSize=True)['data']))
        if shutil.which('pdftotext'):
            text = subprocess.check_output(['pdftotext', str(pdf), '-'], text=True)
        else:
            js = "ObjC.import('PDFKit');function run(args){return ObjC.unwrap($.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(args[0])).string)}"
            text = subprocess.check_output(['osascript', '-l', 'JavaScript', '-e', js, str(pdf)], text=True)
        compact = re.sub(r'\s+', '', text)
        for token in ('ENDCOL', 'LASTFIELD', 'File.Name', 'line1', 'R001', 'R051'):
            self.assertIn(token, compact)
        self.assertFalse(ev("document.querySelector('main details').open"))

    def test_comparison_uses_one_scale_and_preserves_plain_data(self):
        source = (ROOT / 'assets/skeleton.html').read_text()
        def comparison(old, new):
            return ('<table class="table" data-compare-max="100"><caption>Share of sampled users</caption>'
                    '<thead><tr><th>Task</th><th>Before</th><th>After</th></tr></thead>'
                    f'<tbody><tr><th>Review</th><td>{old}</td><td>{new}</td></tr></tbody></table>')
        tables = ''.join(comparison(*values) for values in (
            ('0%', '<b>30.1%</b>'), ('51%', '—'), ('23%', '101%'), ('7%', '8')))
        page = self.page.with_name('comparisons.html')
        page.write_text(source.replace('<main id="doc">', '<main id="doc">' + tables, 1))
        for width in (320, 1440):
            SHOT['render'](self.cdp, page.as_uri(), 'light', width, False, 1)
            ev = self.cdp.eval
            self.assertEqual(ev("Array.from(document.querySelectorAll('table progress'), el => [el.value, el.max])"),
                             [[0, 100], [30.1, 100]])
            widths = ev("Array.from(document.querySelectorAll('table progress'), el => el.clientWidth)")
            self.assertGreater(min(widths), 0)
            self.assertLessEqual(abs(widths[0] - widths[1]), 1)
            md = ev('showMeMarkdown()')
            self.assertEqual(md.count('Share of sampled users'), 4)
            self.assertIn('| Review | 0% | **30.1%** |', md)
            self.assertIn('| Review | 51% | — |', md)

    def test_stack_labels_contrast_with_every_tone_in_both_themes(self):
        tones = ('clay', 'fig', 'sky', 'cactus', 'olive', 'heather', 'kraft', 'manilla')
        stack = ('<div class="smh-stack" role="img" aria-label="tones">'
                 + ''.join(f'<i data-tone="{t}" style="--w:12.5%"><b>1</b></i>' for t in tones) + '</div>')
        page = self.page.with_name('stack-tones.html')
        skeleton = (ROOT / 'assets/skeleton.html').read_text()
        page.write_text(re.sub(r'<main id="doc">.*?</main>', lambda _: '<main id="doc">' + stack + '</main>',
                               skeleton, count=1, flags=re.S))
        contrast = """Array.from(document.querySelectorAll('.smh-stack > i'), seg => {
          const rgb = c => { const x = document.createElement('i'); x.style.color = c; document.body.append(x);
            const v = getComputedStyle(x).color.match(/[\\d.]+/g).slice(0, 3).map(Number); x.remove(); return v; };
          const lum = c => { const [r, g, b] = rgb(c).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
            return .2126 * r + .7152 * g + .0722 * b; };
          const a = lum(getComputedStyle(seg).backgroundColor), b = lum(getComputedStyle(seg.querySelector('b')).color);
          return [seg.dataset.tone, Math.round((Math.max(a, b) + .05) / (Math.min(a, b) + .05) * 10) / 10];
        })"""
        for theme in ('light', 'dark'):
            SHOT['render'](self.cdp, page.as_uri(), theme, 1440, False, 1)
            for tone, ratio in self.cdp.eval(contrast):
                self.assertGreaterEqual(ratio, 3, f'{theme} {tone} stack label contrast {ratio}')

    def panel_page(self, fragment):
        page = self.page.with_name('shared-scale.html')
        skeleton = (ROOT / 'assets/skeleton.html').read_text()
        page.write_text(re.sub(r'<main id="doc">.*?</main>', lambda _: '<main id="doc" data-reading="compare">'
                               + fragment + '</main>', skeleton, count=1, flags=re.S))
        return page

    def test_panel_scale_geometry_table_switch_and_theme(self):
        fragment = (ROOT / 'examples/shared-scale.fragment.html').read_text()
        page = self.panel_page(fragment)
        ev = self.cdp.eval
        for width, theme, paper in ((1440, 'light', 'rgb(250, 249, 245)'), (390, 'dark', 'rgb(20, 20, 19)')):
            SHOT['render'](self.cdp, page.as_uri(), theme, width, False, 1)
            self.assertEqual(ev('getComputedStyle(document.body).backgroundColor'), paper)
            self.assertLessEqual(ev('document.documentElement.scrollWidth'), width)
            marks = ev("Array.from(document.querySelectorAll('.smh-panel-mark progress'), p => [p.value, p.max, p.getBoundingClientRect().width])")
            self.assertEqual([(v, m) for v, m, _ in marks], [(v, 20) for v in (9, 15, 12, 17, 16, 16)])
            widths = [w for _, _, w in marks]
            self.assertGreater(min(widths), 0)
            self.assertLess(max(widths) - min(widths), 1)
            tops = ev("Array.from(document.querySelector('.smh-panel-grid').children, el=>el.offsetTop)")
            self.assertEqual(len(set(tops)), 1 if width == 1440 else 3)
            md = ev('showMeMarkdown()')
            self.assertIn('| 找到可借分馆 | 9/20 | 15/20 |', md)
            self.assertEqual(md.count('16/20'), 2)
            self.assertEqual(md.count('完成数 / 每项 20 个模拟实例'), 1)
            self.assertNotIn('原始数据表', md)
            ev("""const toggle=document.querySelector('.smh-panel-toolbar button');toggle.focus();
                const position=()=>{const r=toggle.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}""")
            before = ev("position()")
            for kind in ('keyDown', 'keyUp'):
                self.cdp.call('Input.dispatchKeyEvent', type=kind, key=' ', code='Space', windowsVirtualKeyCode=32)
            self.assertTrue(ev("document.querySelector('main table').offsetWidth>0 && !document.querySelector('.smh-panel-plot').offsetWidth"))
            self.assertEqual(ev("document.querySelector('.smh-panel-toolbar button').textContent"), '返回图表')
            self.assertEqual(ev('position()'), before)
            self.assertTrue(ev("document.activeElement===toggle"))
            self.assertEqual(ev("document.querySelector('.smh-panel-frame').getAnimations().length"), 0)
            self.assertEqual(ev('showMeMarkdown()'), md)
            ev("document.querySelector('.smh-panel-toolbar button').click()")
            self.cdp.call('Emulation.setEmulatedMedia', media='print')
            self.assertTrue(ev("document.querySelector('.smh-panel-plot').offsetWidth>0 && !document.querySelector('.smh-panel-toolbar button').offsetWidth"))

    def test_panel_reversal_starts_at_the_visible_height(self):
        page = self.panel_page((ROOT / 'examples/shared-scale.fragment.html').read_text())
        ev = self.cdp.eval
        for width in (390, 1440):
            with self.subTest(width=width):
                SHOT['render'](self.cdp, page.as_uri(), 'light', width, False, 1)
                # render() disables motion for screenshots. Exercise the interruptible transition.
                self.cdp.call('Emulation.setEmulatedMedia', media='screen', features=[
                    {'name': 'prefers-reduced-motion', 'value': 'no-preference'}])
                self.assertTrue(ev("""const frame = document.querySelector('.smh-panel-frame');
                    const toggle = frame.querySelector('.smh-panel-toolbar button');
                    const height = () => frame.getBoundingClientRect().height;
                    const chart = height();
                    toggle.click();
                    const [outgoing] = frame.getAnimations();
                    outgoing?.pause();
                    !!outgoing"""), 'Switching to the table should animate the panel height')
                start, midway, reversed_at = ev("""
                    outgoing.currentTime = outgoing.effect.getTiming().duration / 2;
                    const visible = height();
                    toggle.click();
                    const returning = frame.getAnimations();
                    [chart, visible, height()]""")
                self.assertGreater(abs(midway - start), 1)
                self.assertAlmostEqual(reversed_at, midway, delta=0.1, msg='Reversing must not jump')
                self.assertEqual(ev('returning.length'), 1, 'Cancel the previous height animation')
                self.assertEqual(ev('returning[0].finish(); height()'), start)

    def test_panel_validation_is_atomic_and_no_script_keeps_table(self):
        sample = (ROOT / 'examples/shared-scale.fragment.html').read_text()
        table = re.search(r'<table .*?</table>', sample, re.S).group()
        invalid = [table.replace('17/20', value) for value in ('—', '17/25', '17%', '17', '21/20', '-2/20')]
        invalid += [table.replace('max="20"', 'max="0"'), table.replace('<td>9/20', '<td rowspan="2">9/20')]
        plain = re.sub(r'(\d+)/20', r'\1', table)
        pct = re.sub(r'(\d+)/20', r'\1%', table).replace('max="20"', 'max="100"')
        # Zero and exact max, including a new series, use the same scale as the other rows.
        multi = (plain.replace('新版</th>', '新版</th><th>复测</th>')
                 .replace('</td></tr>', '</td><td>0</td></tr>').replace('<td>17</td>', '<td>20</td>'))
        page = self.panel_page(''.join([multi, pct, *invalid]))
        SHOT['render'](self.cdp, page.as_uri(), 'light', 390, False, 1)
        ev = self.cdp.eval
        self.assertEqual(ev("Array.from(document.querySelectorAll('.smh-panel-view'), v=>v.querySelectorAll('progress').length)"), [9, 6])
        self.assertEqual(ev("Array.from(document.querySelector('.smh-panel-view').querySelectorAll('progress'),p=>p.value)"),
                         [9, 15, 0, 12, 20, 0, 16, 16, 0])
        self.assertEqual(ev("Array.from(document.querySelectorAll('main table'),t=>t.offsetWidth>0)"), [False, False]+[True]*len(invalid))
        self.cdp.call('Emulation.setScriptExecutionDisabled', value=True)
        try:
            self.cdp.call('Page.navigate', url=page.as_uri()); self.cdp.wait_event('Page.loadEventFired')
            doc = self.cdp.call('DOM.getDocument')['root']['nodeId']
            query = lambda s: self.cdp.call('DOM.querySelector', nodeId=doc, selector=s)['nodeId']
            self.assertEqual(query('.smh-panel-view'), 0)
            self.assertGreater(self.cdp.call('DOM.getBoxModel', nodeId=query('main table'))['model']['width'], 0)
        finally:
            self.cdp.call('Emulation.setScriptExecutionDisabled', value=False)

    def test_paired_tables_follow_the_longer_heading_and_summary(self):
        def section(heading, summary):
            return (f'<section><h2>{heading}</h2><p>{summary}</p><div class="table-container">'
                    '<table class="table table-numeric"><caption>完成率</caption>'
                    '<thead><tr><th>项目</th><th>上期</th><th>本期</th></tr></thead>'
                    '<tbody><tr><th>查询</th><td>11%</td><td>26%</td></tr></tbody></table></div>'
                    '<footer>来源</footer></section>')
        page = self.panel_page('<div class="reading-grid" data-align="tables">'
                               + section('记录', '短说明') + section('一段较长的标题' * 8, '另一组的解释。' * 20) + '</div>')
        for width in (1440, 390):
            SHOT['render'](self.cdp, page.as_uri(), 'light', width, False, 1)
            left, right = self.cdp.eval("""Array.from(document.querySelectorAll('.reading-grid > section'),
                s => ['h2','p','table','footer'].map(k => {const r=s.querySelector(k).getBoundingClientRect();
                return [r.x,r.top,r.bottom]}))""")
            if width == 1440:
                self.assertLess(left[0][0], right[0][0])
                for a, b in zip(left, right):
                    self.assertAlmostEqual(a[1], b[1], delta=1)
            else:
                self.assertLess(left[-1][2], right[0][1])

    def test_paired_code_and_wrapped_line_gutter(self):
        line = 'wrapped_token_' * 25
        expected = line + '\n\n  end'
        excerpt = ('<figure class="smh-evidence"><figcaption><span class="smh-evidence-name">source</span>'
                   '<span class="smh-evidence-rev">abc</span></figcaption><pre data-wrap="on">'
                   f'<code class="smh-excerpt"><span data-line="999">{line}</span>\n'
                   '<span data-line="1000"></span>\n<span data-line="1001">  end</span></code></pre></figure>')
        page = self.panel_page('<section class="reading-pair" data-align="samples"><header><h2>输入与源码</h2></header>'
                               '<div><figure class="reading-sample"><figcaption><b>输入</b><small>草稿</small></figcaption>'
                               '<pre><code><span class="line-label">3 </span>a\n<mark>4 b</mark></code></pre></figure><p>来源一</p></div>'
                               f'<div>{excerpt}<p>来源二</p></div></section>')
        for width in (1440, 390):
            SHOT['render'](self.cdp, page.as_uri(), 'light', width, False, 1)
            ev = self.cdp.eval
            if width == 1440:
                left, right = ev("""Array.from(document.querySelectorAll('.reading-pair > div'), d =>
                    [d.querySelector('figure'),d.querySelector('pre'),d.querySelector('p')].flatMap(e => {
                    const r=e.getBoundingClientRect();return [r.top,r.bottom]}))""")
                for a, b in zip(left, right):
                    self.assertAlmostEqual(a, b, delta=1)
            self.assertEqual(ev("Array.from(document.querySelectorAll('.reading-sample .code-tools button'), b=>b.textContent)"), ['复制'])
            self.assertNotEqual(ev("getComputedStyle(document.querySelector('.reading-sample mark')).backgroundColor"), 'rgba(0, 0, 0, 0)')
            self.assertEqual(ev("document.querySelector('.smh-excerpt').textContent"), expected)
            self.assertIn(expected, ev('showMeMarkdown()'))
            boxes = ev("""(()=>{const line=document.querySelector('[data-line]');const r=new Range();
                r.selectNodeContents(line);return Array.from(r.getClientRects(),box=>[box.left,box.top])})()""")
            self.assertGreater(len(set(y for _, y in boxes)), 1)
            self.assertLess(max(x for x, _ in boxes) - min(x for x, _ in boxes), 1)
            ev("document.querySelector('.smh-evidence .code-tools button').click()")
            self.assertTrue(ev("(()=>{const c=document.querySelector('.smh-excerpt');return c.scrollWidth>c.clientWidth})()"))
            self.assertLessEqual(ev('document.documentElement.scrollWidth'), width)

    def test_four_panel_and_single_series_layout_and_prose_alignment(self):
        four = ('<section><h2>四组对比</h2><div class="table-container">'
                '<table class="table" data-compare-max="100" data-compare-view="panels"><caption>四组</caption>'
                '<thead><tr><th>任务</th><th>前</th><th>后</th></tr></thead><tbody>'
                '<tr><th>名称换行的第一组任务，仍与其余三组对齐</th><td>62%</td><td>41%</td></tr>'
                '<tr><th>B</th><td>16%</td><td>30%</td></tr>'
                '<tr><th>C</th><td>7%</td><td>16%</td></tr><tr><th>D</th><td>31%</td><td>11%</td></tr>'
                '</tbody></table></div></section>')
        single = ('<section><h2>单系列</h2><div class="table-container">'
                  '<table class="table" data-compare-max="90" data-compare-view="panels"><caption>工单</caption>'
                  '<thead><tr><th>预算</th><th>已解决</th></tr></thead><tbody>'
                  '<tr><th>6,000</th><td>37/90</td></tr><tr><th>40,000</th><td>89.123456/90</td></tr>'
                  '</tbody></table></div></section>')
        prose = ('<div class="reading-grid"><section><h2>短栏</h2><p>短段。</p><p class="src">来源甲</p></section>'
                 '<section><h2>长栏</h2><p>' + '说明文字。' * 35 + '</p><p class="src">来源乙</p></section></div>')
        page = self.panel_page(four + single + prose)
        ev = self.cdp.eval
        for width, expected_rows in ((1440, 1), (760, 2), (390, 4)):
            SHOT['render'](self.cdp, page.as_uri(), 'light', width, False, 1)
            self.assertLessEqual(ev('document.documentElement.scrollWidth'), width)
            tops = ev("Array.from(document.querySelector('.smh-panel-grid[data-panels=\"4\"]').children, el=>el.offsetTop)")
            self.assertEqual(len(set(tops)), expected_rows)
        SHOT['render'](self.cdp, page.as_uri(), 'light', 1440, False, 1)
        first = ev("""Array.from(document.querySelectorAll('[data-panels="4"] > div'),
            el=>el.querySelector('progress').getBoundingClientRect().top)""")
        self.assertEqual(len(set(first)), 1)
        bars = ev("Array.from(document.querySelectorAll('[data-series-count=\"1\"] progress'), p=>{const r=p.getBoundingClientRect();return [r.left,r.top,r.width]})")
        self.assertEqual(len(bars), 2)
        self.assertAlmostEqual(bars[0][0], bars[1][0], delta=1)
        self.assertLess(bars[0][1], bars[1][1])
        self.assertAlmostEqual(bars[0][2], bars[1][2], delta=1)
        fonts = ev("Array.from(document.querySelectorAll('main h2'), h=>getComputedStyle(h).fontFamily)")
        self.assertEqual(len(set(fonts)), 1)
        srcs = ev("Array.from(document.querySelectorAll('.reading-grid .src'), s=>s.getBoundingClientRect().bottom)")
        self.assertAlmostEqual(srcs[0], srcs[1], delta=1)

    def test_outline_tracks_filter_reflow(self):
        self.render(1440)
        ev = self.cdp.eval
        ev("document.querySelector('main').lastElementChild.style.minHeight='180vh';const dest=document.querySelectorAll('main h2')[1]; const field=document.querySelector('.row-finder input'); scrollTo(0,200)")
        frame = 'new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))'
        ev(frame)
        ev("field.value='R051';field.dispatchEvent(new Event('input'))")
        ev(frame)
        ev("dest.scrollIntoView({behavior:'instant'})")
        ev(frame)
        self.assertEqual(ev("document.querySelector('.toc a[aria-current]')?.textContent"), '来源')

    def test_print_discloses_notes_and_restores_screen(self):
        self.render(390)
        ev = self.cdp.eval
        ev("document.querySelector('main').insertAdjacentHTML('beforeend', '<details name=pair open><summary>A</summary>one</details><details name=pair><summary>B</summary>two</details>')")
        state = "Array.from(document.querySelectorAll('main details'), d=>[d.open,d.getAttribute('name')])"
        original = ev(state)
        ev("dispatchEvent(new Event('beforeprint')); dispatchEvent(new Event('beforeprint'))")
        self.assertTrue(all(opened for opened, _ in ev(state)))
        ev("dispatchEvent(new Event('afterprint'))")
        self.assertEqual(ev(state), original)

    def test_section_picker_focus_and_reflow(self):
        for width, theme in ((320, 'dark'), (390, 'light'), (1440, 'dark')):
            self.render(width, theme)
            ev = self.cdp.eval
            self.assertLessEqual(ev('document.documentElement.scrollWidth'), width)
            self.assertEqual(ev("document.querySelector('.toc-jump').offsetWidth>0"), width < 600)
            if width < 600:
                ev("(()=>{const s=document.querySelector('.toc-jump select');s.focus();s.selectedIndex=1;s.dispatchEvent(new Event('change'))})()")
                self.assertEqual(ev('document.activeElement.id'), '记录')
                self.assertEqual(ev('decodeURIComponent(location.hash)'), '#记录')
            else:
                self.assertTrue(ev("document.querySelector('.toc').offsetWidth>0"))
