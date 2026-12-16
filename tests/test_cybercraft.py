"""Exercise the CyberCraft board, track and readers at phone and desktop widths."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

SITE = Path(os.environ.get("PORTFOLIO_SITE", Path(__file__).resolve().parents[1] / "site"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
RACE_ASSETS = ("asphalt.webp", "formula.webp")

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
  const checkLaps = (container, module) => {
    const lessons = container.querySelectorAll('a.cc-lesson');
    check(lessons.length === 8, 'Expected 8 links in module ' + module);
    lessons.forEach((lesson, j) => {
      const id = module + '.' + (j+1);
      check(lesson.offsetWidth && lesson.innerText.match(/\d+\.\d+/)?.[0] === id,
            'Missing or padded number ' + id);
      check(lesson.hash.startsWith('#' + id + '/'), 'Wrong destination for ' + id);
    });
  };
  const space = n => find('#cc-board button[data-space="' + n + '"]');
  const position = n => {
    const selected = document.querySelectorAll('#cc-board button[aria-current="step"]');
    check(selected.length === 1 && selected[0] === space(n), 'Expected piece at ' + n);
    const detail = find('#cc-board-detail');
    check(detail?.querySelector('a.cc-open[href="#module/' + n + '"]')?.offsetWidth,
          'Wrong module link on space ' + n);
    checkLaps(detail, n);
    layout();
  };
  const roll = from => {
    const button = find('#cc-roll');
    check(button?.offsetWidth && !button.disabled, 'Cannot roll at ' + from);
    button.click();
    const dice = [...document.querySelectorAll('.cc-die')].map(d => Number(d.dataset.value));
    check(dice.length === 2 && dice.every(d => Number.isInteger(d) && d >= 1 && d <= 6),
          'Expected two six-sided dice');
    position(Math.min(20, from + dice[0] + dice[1]));
  };
  try {
    const start = find('a.start[href="#roadmap"]');
    check(start?.offsetWidth, 'Missing roadmap start link');
    check(find('.intro h1 .cc-crescent')?.naturalWidth > 0, 'Missing crescent mark');
    layout();
    go(start.hash);
    check(/CyberCraft\s+roadmap/i.test(find('h1')?.innerText), 'Wrong roadmap heading');
    check(find('h1')?.getAttribute('aria-label') === 'CyberCraft Roadmap', 'Incorrect accessible title');
    check(document.querySelectorAll('#cc-board button[data-space]').length === 20,
          'Expected 20 board spaces');
    position(1);
    roll(1);
    find('#cc-reset').click();
    position(1);
    for (let n = 1; n <= 20; n++) {
      check(space(n)?.offsetWidth && space(n).offsetHeight, 'Missing board space ' + n);
      space(n).click();
      position(n);
    }
    space(19).click();
    roll(19);
    find('#cc-reset').click();
    position(1);
    space(7).click();
    go(find('#cc-board-detail a.cc-lesson[href^="#7.2/"]').hash);
    check(find('.reading b')?.innerText.trim() === '7.2', 'Wrong board lap');
    go(find('.reader a[href="#roadmap"]').hash);
    position(7);
    go(find('a[href="#track"]').hash);
    check(find('a[href="#roadmap"]')?.offsetWidth, 'Missing return link from track to board');
    const stops = document.querySelectorAll('article.cc-stop');
    check(stops.length === 20, 'Expected 20 modules, found ' + stops.length);
    const images = document.querySelectorAll('.cc-stops img');
    check(images.length === 1 && images[0].id === 'cc-car' &&
          images[0].src.includes('formula.webp'), 'Expected exactly one Formula car');
    check(!find('.cc-module-art,.cc-landscape,.cc-tower,.cc-flag,.cc-lesson svg,.cc-track svg'),
          'Unexpected decorative artwork on the roadmap');
    stops.forEach((stop, i) => {
      const tracks = stop.querySelectorAll('div.cc-track');
      check(tracks.length === 1 && tracks[0].offsetWidth > 0 && tracks[0].offsetHeight > 0,
            'Missing road in module ' + (i+1));
      check(stop.querySelector('a[href="#module/' + (i+1) + '"]'), 'Missing module link ' + (i+1));
      checkLaps(stop, i+1);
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
      check(find('#cc-car').hidden === !count, 'Car did not follow search visibility');
      if (count === 1) check(shown[0].querySelector('a[href="#module/20"]'), 'Wrong module for 20.8');
      layout();
    }
    go(find('a[href="#roadmap"]').hash);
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
    go('#track');
    for (const module of [12,20,1]) {
      go('#module/' + module);
      go('#track');
      const section = find('.cc-stop.is-current');
      check(section?.dataset.module === String(module), 'Lost position for module ' + module);
      check(find('#cc-jump').value === String(module), 'Unmatched navigator value');
      const car = find('#cc-car');
      const track = section.querySelector('div.cc-track').getBoundingClientRect();
      const box = car.getBoundingClientRect();
      const x = box.left + box.width / 2, y = box.top + box.height / 2;
      check(car.style.transform.includes('translate3d(') && box.width > 0 && box.height > 0,
            'Missing car at module ' + module);
      check(x >= track.left && x <= track.right && y >= track.top && y <= track.bottom,
            'Car outside the current track at module ' + module);
    }
    document.body.textContent = 'PASS ' + (innerWidth <= 600 ? 'phone' : 'desktop');
  } catch (error) { document.body.textContent = error.message; }
});
"""


class CyberCraftTests(unittest.TestCase):
    def test_aerial_assets(self):
        symbol = ElementTree.parse(SITE / "ajrak/cybercraft-symbol.svg")
        self.assertEqual(symbol.findtext("{http://www.w3.org/2000/svg}title"),
                         "CyberCraft double crescent")
        root = SITE / "lecture-apps/cybercraft"
        html = (root / "index.html").read_text()
        for name in RACE_ASSETS:
            self.assertTrue(name in html, f"Missing reference to {name}")
            with (root / name).open("rb") as asset:
                header = asset.read(12)
            self.assertEqual(header[:4] + header[8:], b"RIFFWEBP", name)
        for photo in ("islamabad.webp", "sectors.webp"):
            self.assertFalse(photo in html, f"Obsolete racing photo still referenced: {photo}")

    @unittest.skipUnless(CHROME, "Chrome or Chromium is required for layout measurements")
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
            symbol = Path("ajrak/cybercraft-symbol.svg")
            (Path(tmp) / symbol).parent.mkdir()
            shutil.copyfile(SITE / symbol, Path(tmp) / symbol)
            for name in RACE_ASSETS:
                shutil.copyfile(SITE / "lecture-apps/cybercraft" / name, page.parent / name)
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
