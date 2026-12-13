"""Review drafts, document export and reply export in an offline browser."""
import re
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHOT = runpy.run_path(str(ROOT / "scripts/shoot.py"))
FORM = """<main id="doc" data-review-id="pilot-v1">
<section id="scope" data-annotate><h1>隔离试点</h1></section>
<section id="choice" data-annotate><h2>试点范围</h2>
<fieldset data-decision="scope"><legend>在哪个渠道试点？</legend>
<label><input type="radio" name="scope" value="beta" data-suggested>内部渠道<small>两天可撤回</small></label>
<label><input type="radio" name="scope" value="public">公开渠道<small>需一周</small></label></fieldset>
<fieldset data-decision="owner"><legend>谁来验收？</legend>
<label><input type="radio" name="owner" value="qa" data-suggested>质量团队</label></fieldset>
</section><section id="sources"><h2>口径</h2></section></main>"""


class ReviewReplyTest(unittest.TestCase):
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
        cls.cdp.call("Browser.grantPermissions", permissions=["clipboardReadWrite", "clipboardSanitizedWrite"])
        cls.base = (ROOT / "assets/skeleton.html").read_text()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.page = Path(temp.name, "review.html")

    def render(self, form=FORM):
        self.page.write_text(re.sub(r'<main id="doc">.*?</main>', lambda _: form, self.base, count=1, flags=re.S))
        SHOT["render"](self.cdp, self.page.as_uri(), "light", 390, False, 1)

    def test_reply_and_body_use_separate_markdown(self):
        self.render()
        ev = self.cdp.eval
        before = ev("showMeMarkdown()")
        self.assertIn("内部渠道（作者建议） — 两天可撤回", before)
        self.assertEqual(ev("showMeReply().match(/未作答/g).length"), 2)
        self.assertEqual(ev("document.querySelectorAll('section textarea').length"), 2)
        ev("document.querySelector('[value=public]').click(); document.querySelector('[value=qa]').click()")
        ev("const note = document.querySelector('#choice textarea'); note.value='复查样本。\\n另留一周。'; note.dispatchEvent(new Event('input'))")
        reply = ev("showMeReply()")
        self.assertIn("改选 · 公开渠道（作者建议为「内部渠道」）", reply)
        self.assertIn("采纳建议 · 质量团队", reply)
        self.assertIn("> 复查样本。\n> 另留一周。", reply)
        self.assertIn("pilot-v1", reply)
        self.assertEqual(before, ev("showMeMarkdown()"))
        self.cdp.call("Page.bringToFront")
        x, y = ev("""(() => {
              const button = document.querySelector('[data-copy-review]');
              button.scrollIntoView({block:'center', behavior:'instant'});
              const rect = button.getBoundingClientRect();
              return [rect.x + rect.width/2, rect.y + rect.height/2];
            })()""")
        for event in ("mousePressed", "mouseReleased"):
            self.cdp.call("Input.dispatchMouseEvent", type=event, x=x, y=y, button="left", clickCount=1)
        copied = ev("""new Promise(resolve => {
              const output = document.querySelector('.review-reply output');
              if (output.textContent) return resolve(output.textContent);
              new MutationObserver(() => resolve(output.textContent)).observe(output, {childList:true});
              setTimeout(() => resolve(output.textContent), 2000);
            })""")
        self.assertEqual(copied, "评审回复已复制")
        self.assertEqual(ev("navigator.clipboard.readText()"), reply)
        self.assertFalse(ev("document.documentElement.scrollWidth > innerWidth"))
        self.cdp.call("Emulation.setEmulatedMedia", media="print")
        self.assertFalse(ev("!!document.querySelector('.review-reply').offsetHeight"))
        self.assertFalse(ev("!!document.querySelector('.review-note').offsetHeight"))

    def test_draft_survives_renamed_heading_but_stays_with_its_version(self):
        form = FORM.replace("pilot-v1", "restore-v1")
        self.render(form)
        ev = self.cdp.eval
        ev("document.querySelector('[value=beta]').click(); const note=document.querySelector('#scope textarea'); note.value='保留口径'; note.dispatchEvent(new Event('input'))")
        self.render(form.replace("隔离试点", "灰度试点"))
        self.assertIn("**灰度试点**\n\n> 保留口径", ev("showMeReply()"))
        self.assertTrue(ev("document.querySelector('[value=beta]').checked"))
        ev("document.querySelector('.review-clear').click()")
        self.render(form)
        self.assertFalse(ev("!!document.querySelector('input:checked')"))
        self.assertTrue(ev("document.querySelector('.review-clear').hidden"))
        self.assertIn("保留口径", ev("showMeReply()"))
        self.render(form.replace("restore-v1", "restore-v2"))
        self.assertNotIn("保留口径", ev("showMeReply()"))
        self.assertFalse(ev("!!document.querySelector('input:checked')"))

    def test_copy_failure_keeps_selectable_reply(self):
        self.render(FORM.replace("pilot-v1", "copy-fallback-v1"))
        ev = self.cdp.eval
        ev("""navigator.clipboard.writeText=async()=>{throw new Error('denied')};
              document.execCommand=()=>false;
              document.querySelector('[data-copy-review]').click()""")
        self.assertTrue(ev("""const manual=document.querySelector('.review-reply textarea');
                              !manual.hidden && manual.value===showMeReply() &&
                              manual.selectionStart===0 && manual.selectionEnd===manual.value.length"""))

    def test_without_script_and_without_opt_in(self):
        self.render()
        self.cdp.call("Emulation.setScriptExecutionDisabled", value=True)
        try:
            self.cdp.events.clear()
            self.cdp.call("Page.navigate", url=self.page.as_uri())
            self.cdp.wait_event("Page.loadEventFired")
        finally:
            self.cdp.call("Emulation.setScriptExecutionDisabled", value=False)
        ev = self.cdp.eval
        self.assertEqual(ev("typeof showMeReply"), "undefined")
        ev("document.querySelector('[value=public]').click(); document.querySelector('[value=beta]').click()")
        self.assertEqual(ev("Array.from(document.querySelectorAll('input:checked'), i=>i.value)"), ["beta"])
        self.render(FORM.replace(' data-review-id="pilot-v1"', ""))
        self.assertEqual(ev("typeof showMeReply"), "undefined")
        self.assertEqual(ev("document.querySelectorAll('.review-note,.review-reply').length"), 0)


if __name__ == "__main__":
    unittest.main()
