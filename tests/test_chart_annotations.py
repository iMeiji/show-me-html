"""Exercise the report's real source tables and printed charts in offline Chrome."""
import base64
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHOT = runpy.run_path(str(ROOT / "scripts/shoot.py"))


class ChartAnnotationsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            chrome = SHOT["find_chrome"]()
        except SystemExit as error:
            raise unittest.SkipTest(str(error))
        proc, profile, cls.cdp = SHOT["launch"](chrome)
        cls.addClassCleanup(shutil.rmtree, profile, True)
        cls.addClassCleanup(proc.wait, 10)
        cls.addClassCleanup(cls.cdp.call, "Browser.close")
        cls.cdp.call("Page.enable")
        cls.cdp.call("Network.enable")
        cls.cdp.call("Network.setBlockedURLs", urls=["http://*", "https://*"])
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.page = Path(temp.name, "chart.html")
        cls.base = (ROOT / "assets/skeleton.html").read_text()
        report = (ROOT / "examples/reports/architecture-review.fragment.html").read_text()
        cls.tables = "".join(re.findall(r"<table\b[^>]*data-compare-max=.*?</table>", report, re.S))

    def render(self, width, theme="light", tables=None):
        content = ('<main id="doc" data-reading="compare"><section><h1>指标复核</h1>'
                   '<p style="min-height:120vh">图在首屏以下</p></section><section>'
                   + (self.tables if tables is None else tables) + "</section></main>")
        self.page.write_text(re.sub(r'<main id="doc">.*?</main>', lambda _: content,
                                    self.base, count=1, flags=re.S))
        SHOT["render"](self.cdp, self.page.as_uri(), theme, width, False, 1)

    def test_trend_reference_and_exact_values_across_widths(self):
        md = None
        for width, theme in ((1440, "light"), (390, "dark")):
            self.render(width, theme)
            ev = self.cdp.eval
            points = ev("""Array.from(document.querySelectorAll('#vitals').item(0)
                .previousElementSibling.querySelectorAll('polyline'), line => [
                    line.points.length, line.points[0].y, line.points[12].y,
                    line.hasAttribute('data-focus')])""")
            self.assertEqual([p[0] for p in points], [13, 13, 13])
            self.assertEqual([p[3] for p in points], [False, True, False])
            self.assertAlmostEqual(points[1][1], 100 - 100 * 2.09 / 7, places=4)
            self.assertAlmostEqual(points[1][2], 100 - 100 * 1.86 / 7, places=4)
            self.assertAlmostEqual(ev("document.querySelector('.smh-trend-reference').y1.baseVal.value"),
                                   100 - 100 * 0.47 / 7, places=4)
            self.assertLessEqual(ev("document.documentElement.scrollWidth"), width)
            ev("document.querySelector('#vitals').previousElementSibling.querySelector('button').click()")
            self.assertTrue(ev("!!document.querySelector('#vitals').offsetHeight"))
            current_md = ev("showMeMarkdown()")
            for period in ev("Array.from(document.querySelector('#vitals').tBodies[0].rows, row => "
                             "Array.from(row.cells, cell => cell.textContent.trim()).join(' | '))"):
                self.assertIn("| " + period + " |", current_md)
            self.assertIn("0.47%", current_md)
            if md is not None:
                self.assertEqual(current_md, md)
            md = current_md

    def test_conditional_panel_flag_and_reference(self):
        self.render(390)
        ev = self.cdp.eval
        flagged = ev("Array.from(document.querySelector('#compile').previousElementSibling"
                     ".querySelectorAll('[data-flagged] > strong'), node => node.firstChild.textContent)")
        self.assertEqual(flagged, [":feature:me", ":feature:base", ":feature:moment",
                                   ":feature:discover", ":feature:home"])
        self.assertIn(":feature:home · 异常", ev("showMeMarkdown()"))
        self.assertNotIn(":app · 异常", ev("showMeMarkdown()"))
        positions = ev("""Array.from(document.querySelector('#size').previousElementSibling
            .querySelectorAll('.smh-panel-meter'), track =>
            parseFloat(getComputedStyle(track, '::after').left) / track.getBoundingClientRect().width)""")
        self.assertEqual(len(positions), 6)
        for fraction in positions:
            self.assertAlmostEqual(fraction, 22.2 / 32, places=3)
        # A tie is a legitimate measurement. An incompatible reference unit leaves the raw table intact.
        self.render(390, tables=self.tables.replace("<td>24.5</td>", "<td>35.4</td>")
                    .replace("data-compare-reference>0.47%", "data-compare-reference>0.47"))
        self.assertNotIn(":app · 异常", ev("showMeMarkdown()"))
        self.assertTrue(ev("!!document.querySelector('#vitals').offsetHeight"))
        self.assertFalse(ev("!!document.querySelector('.smh-trend-graphic')"))

    def test_first_print_before_any_scroll(self):
        if not shutil.which("pdftotext") and sys.platform != "darwin":
            self.skipTest("PDF text readback requires pdftotext or macOS PDFKit")
        self.render(390)
        self.assertEqual(self.cdp.eval("scrollY"), 0)
        self.assertGreater(self.cdp.eval("document.querySelector('.smh-trend-graphic').getBoundingClientRect().y"),
                           self.cdp.eval("innerHeight"))
        pdf = self.page.with_suffix(".pdf")
        result = self.cdp.call("Page.printToPDF", preferCSSPageSize=True, printBackground=True)
        pdf.write_bytes(base64.b64decode(result["data"]))
        if shutil.which("pdftotext"):
            text = subprocess.check_output(["pdftotext", str(pdf), "-"], text=True)
        else:
            read_pdf = ("ObjC.import('PDFKit');function run(args){return ObjC.unwrap("
                        "$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(args[0])).string)}")
            text = subprocess.check_output(["osascript", "-l", "JavaScript", "-e", read_pdf, str(pdf)], text=True)
        flat = re.sub(r"\s+", "", text)
        for token in self.cdp.eval("Array.from(document.querySelectorAll('#vitals tbody :is(td,th)'), "
                                   "cell => cell.textContent.trim())"):
            self.assertIn(token, flat)
        for token in ("0.47%", "22.2", "24.5", "17.4", "异常", "末期"):
            self.assertIn(token, flat)
        self.assertFalse(self.cdp.eval("!!document.querySelector('#vitals').offsetHeight"))
