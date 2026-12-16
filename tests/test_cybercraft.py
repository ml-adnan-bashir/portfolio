"""Exercise CyberCraft navigation offline at phone and desktop widths."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SITE = Path(os.environ.get("PORTFOLIO_SITE", Path(__file__).resolve().parents[1] / "site"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")

CHECK = r"""
window.addEventListener('load', () => {
  const find = selector => document.querySelector(selector);
  const check = (ok, message) => { if (!ok) throw Error(message); };
  const layout = () => check(document.documentElement.scrollWidth <= innerWidth + 1,
                              'Horizontal overflow at ' + (location.hash || 'home'));
  const go = hash => {
    history.replaceState(null, '', hash);
    window.dispatchEvent(new HashChangeEvent('hashchange'));
    layout();
  };
  try {
    const start = find('a.start[href="#roadmap"]');
    check(start?.offsetWidth, 'Missing roadmap start link');
    check(find('.intro h1 .cc-crescent')?.naturalWidth > 0, 'Missing crescent mark');
    layout();
    go(start.hash);
    check(/CyberCraft\s+roadmap/i.test(find('h1')?.innerText), 'Wrong roadmap heading');
    check(find('h1')?.getAttribute('aria-label') === 'CyberCraft Roadmap', 'Incorrect accessible title');
    check(document.querySelectorAll('#cc-paddock .cc-shot').length === 5, 'Expected five racing views');
    check(find('#cc-route')?.getTotalLength() > 0, 'Missing circuit');
    const stops = document.querySelectorAll('article.cc-stop');
    check(stops.length === 20, 'Expected 20 modules, found ' + stops.length);
    stops.forEach((stop, i) => {
      const lessons = stop.querySelectorAll('a.cc-lesson');
      check(stop.querySelector('a[href="#module/' + (i+1) + '"]'), 'Missing module link ' + (i+1));
      check(lessons.length === 8, 'Expected 8 links in module ' + (i+1));
      lessons.forEach((lesson, j) => {
        const id = (i+1) + '.' + (j+1);
        check(lesson.offsetWidth && lesson.innerText.match(/\d+\.\d+/)?.[0] === id,
              'Missing or padded number ' + id);
        check(lesson.hash.startsWith('#' + id + '/'), 'Wrong destination for ' + id);
      });
    });
    const jump = find('select#cc-jump');
    check(jump?.options.length === 20 &&
          [...jump.options].every((option, i) => Number(option.value) === i+1),
          'Expected a jump option for each module');
    for (const control of ['#cc-prev', '#cc-next', '#cc-car', '#cc-line']) {
      check(find(control), 'Missing roadmap control ' + control);
    }
    const query = find('#query');
    check(query, 'Missing roadmap search');
    for (const [value, count] of [['20.8', 1], ['zzNoSuchLapzz', 0], ['', 20]]) {
      query.value = value;
      query.dispatchEvent(new Event('input', {bubbles:true}));
      const shown = document.querySelectorAll('article.cc-stop:not([hidden])');
      check(shown.length === count, 'Wrong number of results for "' + value + '"');
      check(find('#cc-paddock').hidden === !count, 'Circuit did not follow search visibility');
      if (count === 1) check(shown[0].querySelector('a[href="#module/20"]'), 'Wrong module for 20.8');
      layout();
    }
    for (const hash of ['#module/1', '#course/01']) {
      go(hash);
      const entries = document.querySelectorAll('section.module');
      check(entries.length === 8 && entries[0].querySelector('.modid')?.innerText.trim() === '1.1',
            'Incorrect module contents at ' + hash);
      check(find('a[href="#roadmap"]') && find('section.module a[href="#1.1/slides/1"]'),
            'Missing module navigation at ' + hash);
    }
    for (const [hash, id, heading] of [
      ['#1.1/slides/1', '1.1', '.slideMeta'],
      ['#7.2/handout/1', '7.2', '.folio'],
      ['#20.8/cheat', '20.8', '.cc-tags'],
      ['#01.01/slides/1', '1.1', '.slideMeta'],
    ]) {
      go(hash);
      check(find('.reading b')?.innerText.trim() === id, 'Wrong reader ID for ' + hash);
      check(find('.reader a[href="#roadmap"]'), 'Missing roadmap link at ' + hash);
      const title = find('#page ' + heading)?.innerText;
      check(title && !/\b(?:lap\s+0\d|0\d+\.\d+|\d+\.0\d+)\b/i.test(title),
            'Missing or padded lap title at ' + hash);
    }
    for (const module of [12,20,1]) {
      go('#module/' + module);
      go('#roadmap');
      const section = find('.cc-stop.is-current');
      check(section?.dataset.module === String(module), 'Lost position for module ' + module);
      check(find('#cc-jump').value === String(module), 'Unmatched navigator value');
      const sector = Math.floor((module-1)/4);
      check(find('.cc-shot.on-air')?.classList.contains('shot-' + sector), 'Wrong scene for module ' + module);
      check(find('#cc-car').getAttribute('transform')?.startsWith('translate('), 'Missing position marker');
    }
    document.body.textContent = 'PASS ' + (innerWidth <= 600 ? 'phone' : 'desktop');
  } catch (error) { document.body.textContent = error.message; }
});
"""


@unittest.skipUnless(CHROME, "Chrome or Chromium is required for layout measurements")
class CyberCraftTests(unittest.TestCase):
    def test_roadmap_and_reader(self):
        html = (SITE / "lecture-apps/cybercraft/index.html").read_text()
        html = re.sub(r'<script[^>]*src="[^"]*page-visits\.js"[^>]*></script>', '', html)
        html = re.sub(r'<iframe id="portfolio-header-frame"[^>]*></iframe>', '', html)
        html = html.replace("<head>", """<head><meta http-equiv="Content-Security-Policy"
            content="default-src 'none'; font-src data:; img-src data: file:;
                     style-src 'unsafe-inline'; script-src 'unsafe-inline'">""", 1)
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "lecture-apps/cybercraft/index.html"
            page.parent.mkdir(parents=True)
            for rel in ["ajrak/cybercraft-symbol.svg", "lecture-apps/cybercraft/circuit/islamabad.webp",
                        "lecture-apps/cybercraft/circuit/sectors.webp"]:
                dest = Path(tmp) / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SITE / rel, dest)
            page.write_text(html.replace("</body>", f"<script>{CHECK}</script></body>"))
            for width, layout in [(390, "phone"), (1364, "desktop")]:
                with self.subTest(layout=layout):
                    result = subprocess.run([
                        CHROME, "--headless", "--disable-background-networking",
                        "--force-prefers-reduced-motion", f"--user-data-dir={tmp}/{layout}",
                        f"--window-size={width},900", "--dump-dom", page.as_uri()
                    ], capture_output=True, text=True, timeout=25)
                    if result.returncode == 127:
                        self.skipTest("Browser executable missing")
                    self.assertEqual(result.returncode, 0, result.stderr[-800:])
                    self.assertIn(f">PASS {layout}</body>", result.stdout[-300:])
