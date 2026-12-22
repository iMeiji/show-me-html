"""Visual details that an overflow check cannot see (offline Chrome, no Python dependencies)."""
import base64
import json
import re
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHOT = runpy.run_path(str(ROOT / 'scripts/shoot.py'))
READINGS = (None, 'verify', 'explain', 'lookup', 'compare')
TONES = ('clay', 'fig', 'sky', 'cactus', 'olive', 'heather', 'kraft', 'manilla')
TITLE = '<h1>底板七周长了六成，<br>主要来自<span class="hl">三次提交</span></h1>'
SRC = '<p class="src">来源：测试数据</p>'

# Number of text lines in a node, ignoring padding and the box of an inner <code>.
LINES = """const lines = node => { const tops = new Set(), walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) { const r = new Range(); r.selectNodeContents(walk.currentNode);
    for (const box of r.getClientRects()) tops.add(Math.round(box.top)); } return tops.size; };"""
# Canvas resolves color-mix() results that computed styles report as oklab().
RATIO = """const ctx = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const lum = c => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = c; ctx.fillRect(0, 0, 1, 1);
    const [r, g, b] = Array.from(ctx.getImageData(0, 0, 1, 1).data, v => { v /= 255;
      return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
    return .2126 * r + .7152 * g + .0722 * b; };
  const ratio = (a, b) => { a = lum(a); b = lum(b); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); };"""


def trend(names):
    rows = ''.join(f'<tr><th>{name}</th><td>{i + 1}</td></tr>' for i, name in enumerate(names))
    return ('<div class="table-container"><table class="table" data-compare-max="20" data-compare-view="trend">'
            f'<caption>体积</caption><thead><tr><th>日期</th><th>总量</th></tr></thead><tbody>{rows}</tbody></table></div>')


class VisualDetailsTest(unittest.TestCase):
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
        cls.cdp.call('Page.enable')
        cls.cdp.call('Network.enable')
        cls.cdp.call('Network.setBlockedURLs', urls=['http://*', 'https://*'])
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.page = Path(temp.name, 'details.html')
        cls.base = (ROOT / 'assets/skeleton.html').read_text(encoding='utf-8')

    def render(self, body, width=1440, theme='light', reading='compare', recipe=None, printing=False, lang=None):
        attr = f' data-reading="{reading}"' if reading else ''
        page = re.sub(r'<main id="doc">.*?</main>', lambda _: f'<main id="doc"{attr}>{body}</main>',
                      self.base, count=1, flags=re.S)
        if recipe:
            page = page.replace('<body>', f'<body data-recipe="{recipe}">', 1)
        if reading == 'editorial':
            page = page.replace(attr, '', 1).replace('<body>', '<body class="editorial">', 1)
        if lang:
            page = page.replace('<html lang="zh-CN">', f'<html lang="{lang}">', 1)
        self.page.write_text(page, encoding='utf-8')
        SHOT['render'](self.cdp, self.page.as_uri(), theme, width, printing, 1)

    def js(self, body):
        return self.cdp.eval('(() => {' + body + '})()')

    def rows(self, clip):
        """Darkest and lightest channel value of every pixel row in a page region."""
        data = self.cdp.call('Page.captureScreenshot', format='png', captureBeyondViewport=True,
                             clip=dict(clip, scale=1))['data']
        return self.cdp.eval("""(async () => { const img = new Image(); img.src = 'data:image/png;base64,' + %s;
            await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
            const x = c.getContext('2d'); x.drawImage(img, 0, 0);
            return Array.from({length: img.height}, (_, y) => { const d = x.getImageData(0, y, img.width, 1).data;
              let lo = 255, hi = 0; for (let i = 0; i < d.length; i += 4) { lo = Math.min(lo, d[i]); hi = Math.max(hi, d[i]); }
              return [lo, hi]; }); })()""" % json.dumps(data))

    def test_h1_and_h2_share_the_serif_in_every_layout(self):
        body = (f'<section>{TITLE}</section><section><h2>一节</h2><h3>小节</h3></section>'
                '<section class="reading-pair"><header><h2>判断</h2></header><div>a</div><div>b</div></section>'
                '<section><div class="reading-grid"><section><h2>并排</h2></section></div></section>')
        for reading, recipe in [(r, None) for r in READINGS] + [(None, 'incident-report')]:
            with self.subTest(reading=reading, recipe=recipe):
                self.render(body, reading=reading, recipe=recipe)
                fonts = self.js("""const probe = document.body.appendChild(document.createElement('i'));
                    const family = name => { probe.style.fontFamily = `var(--font-${name})`; return getComputedStyle(probe).fontFamily; };
                    const read = s => Array.from(document.querySelectorAll(s), h => [getComputedStyle(h).fontFamily, getComputedStyle(h).fontWeight]);
                    return {serif: family('serif'), sans: family('sans'), title: read('main :is(h1, h2)'), small: read('main h3')};""")
                self.assertEqual(fonts['title'], [[fonts['serif'], '400']] * 4)
                self.assertEqual(fonts['small'], [[fonts['sans'], '600']])

    def test_highlight_never_covers_the_line_above(self):
        for reading, recipe, lang in [(r, None, None) for r in (*READINGS, 'editorial')] + [
                (None, 'incident-report', None), (None, 'incident-report', 'en')]:
            for width in (390, 1440):
                with self.subTest(reading=reading, recipe=recipe, lang=lang, width=width):
                    self.render(f'<section>{TITLE}</section>', width, reading=reading, recipe=recipe, lang=lang)
                    box = self.js("""const h = document.querySelector('h1').getBoundingClientRect(), m = document.querySelector('.hl').getBoundingClientRect();
                        return {x: m.left + 3, y: h.top + scrollY, width: m.width - 6, height: h.height + 12,
                                line: parseFloat(getComputedStyle(document.querySelector('h1')).lineHeight)};""")
                    line = round(box.pop('line'))
                    painted = [y for y, (_, light) in enumerate(self.rows(box)) if light < 110]
                    self.js("const m = document.querySelector('.hl'); m.style.background = 'none'; m.style.color = 'inherit';")
                    ink = [y for y, (dark, _) in enumerate(self.rows(box)) if dark < 150]
                    above = [y for y in ink if y < line]
                    answer = [y for y in ink if y > above[-1] + 1 and y >= line - 4]
                    self.assertTrue(painted and above and answer)
                    self.assertGreater(painted[0], above[-1], 'highlight covers the previous line')
                    self.assertLessEqual(painted[0], answer[0], 'highlight starts below the answer')
                    self.assertGreaterEqual(painted[-1], answer[-1], 'highlight ends above the answer')

    def test_highlight_survives_printing_without_backgrounds(self):
        self.render(f'<section>{TITLE}</section>', 718, printing=True)
        self.assertEqual(self.js("return getComputedStyle(document.querySelector('.hl')).printColorAdjust"), 'exact')

    def test_light_text_on_dark_fills_keeps_its_fill_on_paper(self):
        self.render("""<section><h1>打印</h1><article class="card" data-variant="ink"><p>结论</p></article>
            <button class="btn">主要</button><button class="btn" data-variant="destructive">删除</button></section>
            <section data-recipe="animation-proto"><div class="prototype-stage">舞台</div></section>
            <section data-recipe="feature-explainer"><div class="request-path"><div><p>一步</p></div></div></section>""", 718, printing=True)
        self.assertEqual(self.js("""return ['.card', 'main .btn:not([data-variant])', 'main .btn[data-variant]', '.prototype-stage'].map(s => getComputedStyle(document.querySelector(s)).printColorAdjust)
            .concat(getComputedStyle(document.querySelector('.request-path > div'), '::before').printColorAdjust)"""), ['exact'] * 5)

    def test_short_values_stay_whole_on_screen_and_paper(self):
        note = 'Add interactive architecture reviews, annotated charts and article layouts for every report'
        row = (f'<tr><td>12-13</td><td><code>ff423bb</code></td><td>{note}</td><td class="num">180.6</td>'
               '<td class="num">+19.3</td><td class="num">3715</td><td class="num">380</td></tr>')
        heads = ''.join(f'<th>{h}</th>' for h in ('日期', '提交', '说明', '体积 KB', '变化 KB', '新增行', '删除行'))
        table = (f'<section><h1>清单</h1><div class="table-container"><table class="table sortable" data-find-rows>'
                 f'<thead><tr>{heads}</tr></thead><tbody>{row * 3}</tbody></table></div></section>')
        for width, printing in ((1440, False), (390, False), (718, True)):
            with self.subTest(width=width, printing=printing):
                self.render(table, width, printing=printing)
                split = self.js(LINES + """return Array.from(document.querySelectorAll('tbody td'))
                    .filter(c => !c.textContent.includes(' ') && lines(c) > 1).map(c => c.textContent)""")
                self.assertEqual(split, [])
                heads_split = self.js(LINES + """return Array.from(document.querySelectorAll('thead th'))
                    .filter(c => lines(c) > c.textContent.trim().split(/\\s+/).length).map(c => c.textContent)""")
                self.assertEqual(heads_split, [])
        self.assertLessEqual(self.js("return document.querySelector('table').getBoundingClientRect().right"), 718)

    def test_many_short_columns_still_fit_the_paper(self):
        cells = ''.join('<td>2026-12-22</td>' for _ in range(12))
        heads = ''.join(f'<th>Column{i}</th>' for i in range(12))
        self.render(f'<section><h1>宽表</h1><div class="table-container"><table class="table" data-find-rows><thead><tr>{heads}</tr></thead>'
                    f'<tbody><tr>{cells}</tr></tbody></table></div></section>', 718, printing=True)
        right, column = self.js("return [document.querySelector('table').getBoundingClientRect().right, document.querySelector('#doc').getBoundingClientRect().right]")
        self.assertLessEqual(right, column + 1)

    def test_short_value_mark_follows_the_text_at_print_time(self):
        self.render('<section><h1>清单</h1><table class="table"><tbody><tr><td>12-13</td></tr></tbody></table></section>')
        self.assertTrue(self.js("return document.querySelector('td').hasAttribute('data-short')"))
        self.js("document.querySelector('td').textContent = 'x'.repeat(80); dispatchEvent(new Event('beforeprint'))")
        self.assertFalse(self.js("return document.querySelector('td').hasAttribute('data-short')"))

    def test_headings_figures_and_sources_keep_one_rhythm(self):
        figure = '<figure class="fig-box"><div class="fig-head"><span class="fig-title">图</span></div><p class="src">图源</p></figure>'
        board = '<div class="smh-board"><div class="lane"><h3>列</h3></div></div>'
        blocks = (trend(['一', '二', '三']), figure, board)
        body = '<section><h1>节奏</h1></section>' + ''.join(
            f'<section class="case"><{h}>标题</{h}>{block}{SRC}</section>' for h in ('h2', 'h3') for block in blocks)
        self.render(body)
        gaps = self.js("""return Array.from(document.querySelectorAll('.case'), s => { const [a, b, c] = Array.from(s.children, e => e.getBoundingClientRect());
            return [Math.round(b.top - a.bottom), Math.round(c.top - b.bottom)]; })""")
        self.assertEqual(gaps, [[20, 12]] * 3 + [[16, 12]] * 3)
        inset = self.js("""const f = document.querySelector('.fig-box').getBoundingClientRect();
            return [document.querySelector('.fig-head').getBoundingClientRect().top - f.top, f.bottom - document.querySelector('.fig-box .src').getBoundingClientRect().bottom]""")
        self.assertAlmostEqual(inset[0], inset[1], delta=1)

    def test_paired_excerpts_align_with_prose_and_stay_apart(self):
        excerpt = '<figure class="smh-evidence"><figcaption>a.css:1</figcaption><pre><code>a {}</code></pre></figure>'
        self.render(f'<section class="reading-pair"><header><h2>判断</h2></header><div><p>解释</p></div><div>{excerpt * 2}</div></section>')
        text, first, end, second = self.js("""const f = document.querySelectorAll('.smh-evidence'), r = e => e.getBoundingClientRect();
            return [r(document.querySelector('.reading-pair p')).top, r(f[0]).top, r(f[0]).bottom, r(f[1]).top]""")
        self.assertAlmostEqual(text, first, delta=1)
        self.assertAlmostEqual(second - end, 20, delta=1)

    def test_rarely_used_controls_render_as_designed(self):
        card = '<article class="card"><header><h4>标题</h4><span class="badge">在架</span></header><section><p>正文</p></section></article>'
        lane = f'<section class="lane" data-tone="sky"><h3><span class="badge" data-tone="sky">列</span></h3>{card * 2}</section>'
        self.render(f"""<section><h1>控件</h1>
            <math display="block"><mfrac><mi>a</mi><mi>b</mi></mfrac></math>
            <button class="btn" id="off" data-variant="outline" aria-pressed="false">关</button><button class="btn" id="on" data-variant="outline" aria-pressed="true">开</button>
            <button class="btn" id="md">按钮</button><button class="btn" id="lg" data-size="lg">按钮</button>
            <div class="input-group"><input class="input"><button class="btn">查找</button></div>
            <fieldset class="fieldset"><legend>组</legend><div class="field"><label><input type="checkbox" disabled> 不可用</label></div></fieldset>
            <nav class="breadcrumb"><ol><li>首页</li></ol></nav><aside class="method-rail"><p id="rail">口径</p></aside>{card}</section>
            <section data-recipe="approach-compare"><div class="comparison-grid">{card * 2}<p class="recommendation">建议</p></div></section>
            <section data-recipe="pr-writeup"><div class="file-tour"><div data-step="01"><strong id="step">a.py</strong></div></div></section>
            <section data-recipe="triage-board"><div class="board">{lane}</div></section>
            <section data-recipe="text-tuner"><div class="tuner-workspace"><div style="height:40rem">a</div><div id="short">b</div></div></section>""")
        got = self.js("""const q = s => document.querySelector(s), r = s => q(s).getBoundingClientRect(), c = s => getComputedStyle(q(s));
            const main = r('#doc > section'), lane = r('.lane'), cards = document.querySelectorAll('.lane .card');
            return {fraction: r('mfrac').width, column: main.width, pressed: c('#on').backgroundColor !== c('#off').backgroundColor,
              larger: r('#lg').width > r('#md').width && r('#lg').height > r('#md').height, corner: c('.input-group .btn').borderStartStartRadius,
              fieldset: r('.fieldset').left - main.left, disabled: c('.fieldset label').opacity,
              small: [c('.breadcrumb li').fontSize, c('#rail').fontSize], header: Math.abs(r('.card h4').top - r('.card .badge').top),
              options: r('.comparison-grid').right - r('.comparison-grid > .card:nth-child(2)').right,
              step: r('#step').left - r('.file-tour').left, inset: cards[0].getBoundingClientRect().left - lane.left,
              between: cards[1].getBoundingClientRect().top - cards[0].getBoundingClientRect().bottom, tuner: r('.tuner-workspace').bottom - r('#short').bottom};""")
        self.assertLess(got['fraction'], got['column'] / 4)
        self.assertTrue(got['pressed'], 'a pressed button looks like the others')
        self.assertTrue(got['larger'], 'the large button is not larger')
        self.assertEqual([got['corner'], got['disabled'], got['small']], ['0px', '0.5', ['13px', '14px']])
        self.assertLess(got['header'], 4)
        for key, value in (('fieldset', 0), ('options', 0), ('step', 64), ('inset', 12), ('between', 8), ('tuner', 1)):
            self.assertAlmostEqual(got[key], value, delta=1, msg=key)

    def test_dialog_inside_a_section_opens_in_the_middle(self):
        dialog = '<dialog><header><h3>确认</h3></header><section><p>说明</p></section><footer><form method="dialog"><button class="btn">取消</button><button class="btn">确定</button></form></footer></dialog>'
        for width in (390, 1440):
            with self.subTest(width=width):
                self.render(f'<section><h1>对话框</h1>{dialog}</section>', width)
                x, y, gap = self.js("""const d = document.querySelector('main dialog'); d.showModal(); const r = d.getBoundingClientRect();
                    const [a, b] = Array.from(d.querySelectorAll('.btn'), e => e.getBoundingClientRect());
                    return [(r.left + r.right) / 2 - document.documentElement.clientWidth / 2, (r.top + r.bottom) / 2 - innerHeight / 2, b.left - a.right];""")
                self.assertAlmostEqual(x, 0, delta=1)
                self.assertAlmostEqual(y, 0, delta=1)
                self.assertAlmostEqual(gap, 10, delta=1)

    def test_every_css_variable_without_fallback_is_defined(self):
        defined = set(re.findall(r'(--[\w-]+)\s*:', self.base)) | set(re.findall(r"setProperty\(\s*['\"](--[\w-]+)", self.base))
        used = set(re.findall(r'var\((--[\w-]+)\s*\)', self.base))
        # --w is the bar length that each page writes on its own markup.
        self.assertEqual(used - defined - {'--w'}, set())

    def test_code_buttons_are_equal_icons_and_leave_room_above(self):
        excerpt = '<figure class="smh-evidence"><figcaption class="src"><span class="smh-evidence-name">assets/skeleton.html:2946</span></figcaption><pre><code>a {}</code></pre></figure>'
        for width, face in ((1440, 28), (390, 44)):
            with self.subTest(width=width):
                self.render(f'<section><h1>代码</h1>{excerpt}<pre><code>b {{}}</code></pre></section>', width)
                state = """Array.from(document.querySelectorAll('.code-tools .btn'), b => [b.offsetWidth, b.offsetHeight,
                    b.textContent.trim(), b.ariaLabel, b.title, b.querySelectorAll('svg:not([hidden])').length])"""
                idle = [[face, face, '', '自动换行', '自动换行', 1], [face, face, '', '复制代码', '复制代码', 1]] * 2
                self.assertEqual(self.cdp.eval(state), idle)
                self.js("navigator.clipboard.writeText = async () => {}; document.querySelectorAll('.code-tools .btn:last-child').forEach(b => b.click())")
                self.settle()
                done = self.cdp.eval(state)
                self.assertEqual([row[3] for row in done], ['自动换行', '代码 已复制'] * 2)
                self.assertEqual([row[:3] + row[5:] for row in done], [row[:3] + row[5:] for row in idle])
                self.assertEqual(self.js(LINES + "return lines(document.querySelector('.smh-evidence-name'))"), 1)
                self.assertGreaterEqual(self.js("""const c = document.querySelector('figcaption'), r = e => e.getBoundingClientRect().top;
                    return Math.min(...Array.from(c.querySelectorAll('.smh-evidence-name, svg:not([hidden])'), e => r(e) - r(c)))"""), 10)

    def test_trend_ticks_sit_under_their_points_and_never_collide(self):
        weeks = ['11-02', '11-09', '11-16', '11-23', '11-30', '12-07', '12-14', '12-21']
        months = [f'2026 年 {m} 月' for m in range(1, 13)] + ['2027 年 1 月']
        for names, width, least in ((weeks, 1440, 4), (weeks, 320, 3), (months, 1440, 5), (months, 320, 2), (weeks[:2], 390, 2)):
            with self.subTest(periods=len(names), width=width):
                self.render(f'<section><h1>趋势</h1>{trend(names)}</section>', width)
                ticks, plot = self.js("""const s = document.querySelector('.smh-trend-graphic svg').getBoundingClientRect();
                    return [Array.from(document.querySelectorAll('.smh-trend-x span'), t => { const r = t.getBoundingClientRect(); return [t.textContent, r.left, r.right]; }), [s.left, s.width]]""")
                self.assertGreaterEqual(len(ticks), least)
                self.assertEqual([ticks[0][0], ticks[-1][0]], [names[0], names[-1]])
                for name, left, right in ticks[1:-1]:
                    point = plot[0] + plot[1] * names.index(name) / (len(names) - 1)
                    self.assertAlmostEqual((left + right) / 2, point, delta=1.5)
                for (_, _, right), (_, left, _) in zip(ticks, ticks[1:]):
                    self.assertGreaterEqual(left - right, 6)

    def test_chart_labels_are_at_least_twelve_pixels(self):
        figure = '<figure class="fig-box"><div class="fig-head"><span class="fig-title">图</span><span class="fig-sub">KB</span></div></figure>'
        self.render(f'<section><h1>字号</h1>{trend(["一", "二", "三"])}{figure}</section>', 390)
        sizes = self.js("""return Array.from(document.querySelectorAll('.smh-panel-toolbar span, .smh-panel-toolbar button, .smh-trend-key span, .smh-trend-x span, .smh-trend-y span, .fig-sub'),
            e => parseFloat(getComputedStyle(e).fontSize))""")
        self.assertGreaterEqual(min(sizes), 12)

    def test_lane_label_reads_as_a_label_in_both_themes(self):
        lanes = ''.join(f'<div class="lane" data-tone="{t}"><h3><span class="badge" data-tone="{t}">状态</span></h3></div>' for t in TONES)
        for theme in ('light', 'dark'):
            self.render(f'<section><h1>看板</h1><div class="smh-board">{lanes}</div></section>', theme=theme)
            for tone, fill, text in self.js(RATIO + """return Array.from(document.querySelectorAll('.lane'), l => { const b = getComputedStyle(l.querySelector('.badge'));
                return [l.dataset.tone, ratio(b.backgroundColor, getComputedStyle(l).backgroundColor), ratio(b.color, b.backgroundColor)]; })"""):
                with self.subTest(theme=theme, tone=tone):
                    self.assertGreaterEqual(fill, 1.15)
                    self.assertGreaterEqual(text, 4.5)

    def test_header_edges_match_the_reading_column(self):
        body = '<section><h1>页眉</h1></section><section><h2>一</h2></section><section><h2>二</h2></section>'
        for width in (768, 1024, 1280, 1366, 1440, 1920):
            for reading in ('compare', 'lookup', 'explain', 'editorial'):
                with self.subTest(width=width, reading=reading):
                    self.render(body, width, reading=reading)
                    title, switch, column = self.js("""const r = s => document.querySelector(s).getBoundingClientRect();
                        return [r('.chrome-title').left, r('.theme-switch').right, [r('#doc > section').left, r('#doc > section').right]]""")
                    self.assertAlmostEqual(title, column[0], delta=1)
                    self.assertAlmostEqual(switch, column[1], delta=1)

    def test_focusing_the_header_does_not_move_the_page(self):
        body = '<section><h1>页眉</h1></section>' + '<section style="min-height:90vh"><h2>一节</h2></section>' * 6
        for width in (390, 1440):
            with self.subTest(width=width):
                self.render(body, width)
                self.cdp.eval("document.querySelectorAll('main h2')[3].scrollIntoView({behavior: 'instant'})")
                before = self.cdp.eval('scrollY')
                self.assertGreater(before, 0)
                for selector in ('.toc-jump', '[data-copy-md]', '[data-theme-set=dark]'):
                    self.js(f"document.querySelector('{selector}').focus()")
                    self.settle()
                    self.assertEqual(self.cdp.eval('scrollY'), before, selector)

    def press(self, key, code):
        for kind in ('keyDown', 'keyUp'):
            self.cdp.call('Input.dispatchKeyEvent', type=kind, key=key, code=key, windowsVirtualKeyCode=code,
                          **({'text': '\r'} if key == 'Enter' and kind == 'keyDown' else {}))

    def tap(self, selector):
        x, y = self.js(f"const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]")
        for kind in ('mousePressed', 'mouseReleased'):
            self.cdp.call('Input.dispatchMouseEvent', type=kind, x=x, y=y, button='left', clickCount=1)
        self.settle()

    def settle(self):
        self.cdp.eval('new Promise(r => setTimeout(r, 80))')

    def test_section_menu_is_our_own_and_leaves_no_selected_state(self):
        body = '<section><h1>目录</h1></section>' + ''.join(
            f'<section style="min-height:90vh"><h2>第 {i} 节</h2><h3>小节 {i}</h3></section>' for i in range(1, 13))
        opened = "return document.querySelector('.toc-menu').matches(':popover-open')"
        for width, theme in ((320, 'dark'), (390, 'light'), (1024, 'light')):
            with self.subTest(width=width):
                self.render(body, width, theme)
                self.assertEqual(self.js("return document.querySelectorAll('.page-chrome select').length"), 0)
                idle = self.js("const c = getComputedStyle(document.querySelector('.toc-jump')); return [c.backgroundColor, c.outlineStyle]")
                self.tap('.toc-jump')
                self.assertTrue(self.js(opened))
                self.assertEqual(self.js("return document.querySelector('.toc-jump').ariaExpanded"), 'true')
                left, right, bottom, height = self.js("const r = document.querySelector('.toc-menu').getBoundingClientRect(); return [r.left, r.right, r.bottom, innerHeight]")
                self.assertGreaterEqual(left, 0)
                self.assertLessEqual(right, width)
                self.assertLessEqual(bottom, height)
                self.assertGreaterEqual(self.js("return Math.min(...Array.from(document.querySelectorAll('.toc-menu a'), a => a.offsetHeight))"), 44)
                self.tap('.toc-menu a:nth-child(3)')
                self.assertFalse(self.js(opened))
                self.assertEqual(self.js("return document.activeElement.textContent"), '第 2 节')
                self.assertEqual(self.js("return getComputedStyle(document.activeElement).outlineStyle"), 'none')
                self.cdp.call('Input.dispatchMouseEvent', type='mouseMoved', x=5, y=400)
                self.settle()
                self.assertEqual(self.js("const c = getComputedStyle(document.querySelector('.toc-jump')); return [c.backgroundColor, c.outlineStyle]"), idle)
                # Reopening marks the section being read. Escape hands focus back to the button.
                self.cdp.eval("document.querySelectorAll('main h2')[4].scrollIntoView({behavior: 'instant'})")
                self.settle()
                self.js("document.querySelector('.toc-jump').focus()")
                self.press('Enter', 13)
                self.settle()
                self.assertEqual(self.js("return [document.activeElement.textContent, document.activeElement.getAttribute('aria-current')]"), ['第 5 节', 'location'])
                self.press('ArrowDown', 40)
                self.assertEqual(self.js("return document.activeElement.textContent"), '小节 5')
                self.press('Escape', 27)
                self.settle()
                self.assertFalse(self.js(opened))
                self.assertTrue(self.js("return document.activeElement.matches('.toc-jump')"))
                self.tap('.toc-jump')
                self.cdp.call('Input.dispatchMouseEvent', type='mousePressed', x=5, y=500, button='left', clickCount=1)
                self.cdp.call('Input.dispatchMouseEvent', type='mouseReleased', x=5, y=500, button='left', clickCount=1)
                self.settle()
                self.assertFalse(self.js(opened))
                self.assertNotIn('跳到章节', self.cdp.eval('showMeMarkdown()'))


if __name__ == '__main__':
    unittest.main()
