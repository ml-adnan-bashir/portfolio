"""Exercise the CyberCraft introduction, scrolling board and readers on phones and desktops."""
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

CHECK = r"""
window.addEventListener('load', () => {
  const find = selector => document.querySelector(selector);
  const check = (ok, message) => { if (!ok) throw Error(message); };
  const layout = () => check(document.documentElement.scrollWidth <= innerWidth + 1,
                              'Horizontal overflow at ' + (location.hash || 'home'));
  const checkIntro = () => {
    // Chrome runs with reduced motion. No part of the introduction should
    // depend on an animation completing before it becomes readable.
    const mark = find('.intro h1[aria-label="CyberCraft"] svg.cc-wordmark');
    check(mark, 'Missing accessible CyberCraft wordmark');
    const pair = [...mark.querySelectorAll('.cc-pair path')];
    check(pair.length === 2, 'Expected the CC monogram');
    const initials = mark.querySelectorAll('path.cc-initial');
    const rest = mark.querySelectorAll('.cc-rest');
    check(initials.length === 2 && rest.length === 2, 'Expected two initials and two word endings');
    const letters = [initials[0], rest[0], initials[1], rest[1]];
    const centers = letters.map(el => {
      const box = el.getBoundingClientRect();
      return box.left + box.width / 2;
    });
    check(centers.every((x, i) => !i || x > centers[i-1]), 'Wordmark did not resolve to C-yber-C-raft');
    check(pair.every(el => el.getBoundingClientRect().bottom < initials[0].getBoundingClientRect().top),
          'CC must sit above the name');
    const tagline = find('.intro .craft-tagline');
    check(tagline?.textContent === 'Forge your own path. Learn, build, and secure.', 'Incorrect tagline');
    const words = [...tagline.querySelectorAll('.cc-word')];
    check(words.map(el => el.textContent.replace(/[.,]/g, '').trim()).join(' ') ===
          'Forge your own path Learn build and secure' && words.length === 8, 'Expected one reveal per tagline word');
    const colors = ['learn', 'build', 'secure'].map(word => getComputedStyle(find('.craft-' + word)).color);
    check(new Set(colors).size === 3, 'Expected distinct tagline colors');
    const crescent = find('.craft-secure .craft-c');
    check(crescent?.textContent === 'c' && getComputedStyle(crescent).backgroundImage.includes('cybercraft-symbol.svg'),
          'Missing brand initial in secure');
    const swap = crescent.getAnimations().find(a => a.animationName === 'cc-secure-swap');
    check(swap?.playState === 'running', 'The color toggle should run even with reduced motion');
    const positions = [0.25, 0.75, 1.25].map(phase => {
      swap.currentTime = phase * swap.effect.getTiming().duration;
      return getComputedStyle(crescent).backgroundPositionX;
    });
    check(positions.join(',') === '0%,100%,0%', 'The C should cycle through both logo colors');
    for (const el of [...pair, ...letters, ...words, find('.introGo .start')]) {
      const rect = el.getBoundingClientRect();
      check(rect.width > 0 && rect.height > 0 && rect.left >= -1 && rect.right <= innerWidth + 1,
            'Clipped introduction element: ' + el.getAttribute('class'));
      for (let ancestor = el; ancestor; ancestor = ancestor.parentElement) {
        const style = getComputedStyle(ancestor);
        check(style.opacity > 0 && style.visibility === 'visible',
              'Hidden introduction element: ' + el.getAttribute('class'));
      }
    }
    layout();
  };
  const checkPromo = () => {
    const watch = find('.introGo button#watch-promo');
    check(watch?.offsetWidth && watch.getBoundingClientRect().top >= find('.introGo .start').getBoundingClientRect().bottom - 1,
          'Expected a promo button below Explore CyberCraft');
    check(!find('#cc-promo[open]') && !find('#cc-promo')?.offsetWidth, 'Promo should start hidden');
    watch.focus();
    watch.click();
    const dialog = find('dialog#cc-promo');
    check(dialog?.open && dialog.offsetWidth, 'Watch promo did not open the player');
    layout();
    const toggle = find('#promo-toggle');
    const label = () => toggle.getAttribute('aria-label') || toggle.textContent;
    check(/pause/i.test(label()), 'Promo did not start playing');
    toggle.click();
    check(/play|resume/i.test(label()), 'Promo did not pause');
    toggle.click();
    check(/pause/i.test(label()), 'Promo did not resume');
    toggle.click();
    const seek = find('#promo-seek'), canvas = dialog.querySelector('canvas');
    check(canvas.getAttribute('aria-label').endsWith('Designed with love by ADNAN BASHIR.'),
          'Missing accessible promo credit');
    seek.value = seek.max;
    seek.dispatchEvent(new Event('input'));
    check(find('#promo-time').textContent === '0:21 / 0:21' && /play/i.test(label()),
          'The promo should stop on its three-second credit');
    const {width, height} = canvas;
    const ctx = canvas.getContext('2d');
    const pixels = ctx.getImageData(0, Math.floor(height / 2), width, 1).data;
    const colors = [];
    for (let i = 0; i < pixels.length; i += 4) {
      const [r, g, b] = pixels.subarray(i, i+3);
      if (r > 180 && g < 60 && b < 85) colors.push('red');
      else if (Math.max(r, g, b) < 65) colors.push('black');
    }
    check(pixels.slice(0, 4).every(c => c === 255) && colors[0] === 'black' &&
          colors.includes('red') && colors.at(-1) === 'black',
          'Expected a red heart between black words on white');
    find('#promo-replay').click();
    check(/pause/i.test(label()) && seek.valueAsNumber === 0, 'Replay did not restart playback');
    find('#promo-close').click();
    check(!dialog.open && document.activeElement === watch, 'Close should return focus to Watch promo');
  };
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
  const topicLabels = (container, n) => {
    const list = container?.querySelector(':scope > p + ul.cc-topics');
    check(list?.offsetWidth, 'Missing topic list after the introduction for module ' + n);
    const items = [...list.querySelectorAll(':scope > li')];
    const labels = items.map(li => li.textContent.trim());
    check(labels.length >= 5 && labels.every(Boolean) && new Set(labels).size === labels.length,
          'Expected at least five distinct topic labels for module ' + n);
    check(items.every(li => li.offsetWidth && getComputedStyle(li).visibility === 'visible'),
          'Hidden topic in module ' + n);
    if (n === 5) check(labels.includes('Python'), 'Missing Python topic in module 5');
    return labels;
  };
  const space = n => find('#cc-board button[data-space="' + n + '"]');
  const section = n => find('#cc-board-detail section.cc-stop[data-module="' + n + '"]');
  const overview = () => {
    const width = find('.cc-board-page').getBoundingClientRect().width;
    check(find('#cc-board').getBoundingClientRect().width >= width * .95, 'Overview is too narrow');
    const ribbon = find(innerWidth > 740 ? '#cc-board .cc-ribbon' : '#cc-board .cc-phone-path');
    check(ribbon?.getBoundingClientRect().width && getComputedStyle(ribbon).visibility === 'visible',
          'Missing curved path in the overview');
    const rect = n => space(n).getBoundingClientRect();
    if (innerWidth > 740) {
      check(rect(1).top > rect(7).top && rect(7).top < rect(14).top && rect(14).top > rect(20).top,
            'Overview should follow the same bends as the docked board');
    } else {
      check(rect(1).top < rect(20).top && rect(1).left < rect(3).left,
            'Phone overview should follow a vertical curve');
    }
    const colors = ['#9f3746','#c2603c','#db9b37','#32837c','#174e48'];
    const zone = el => getComputedStyle(el).getPropertyValue('--zone').trim().toLowerCase();
    for (let n = 1; n <= 20; n++) {
      const name = space(n).querySelector('.cc-space-name');
      const full = section(n).querySelector('h2').textContent.trim();
      check(name?.getBoundingClientRect().width && name.textContent.trim() &&
            name.textContent.length <= 25 && space(n).getAttribute('aria-label').includes(full),
            'Missing short label or full module name ' + n);
      const hint = space(n).querySelector('.cc-hint');
      const summary = document.getElementById(space(n).getAttribute('aria-describedby'));
      const words = summary?.textContent.trim().split(/\s+/).length;
      check(hint?.contains(summary) && words >= 8 && words <= 12, 'Missing short preview ' + n);
      check(zone(space(n)) === colors[Math.floor((n-1)/4)] && zone(section(n)) === zone(space(n)),
            'Incorrect board or module color ' + n);
    }
  };
  const position = n => {
    const selected = document.querySelectorAll('#cc-board button[aria-current="step"]');
    check(selected.length === 1 && selected[0] === space(n), 'Expected board space ' + n);
    const current = document.querySelectorAll('#cc-board-detail section.is-current');
    check(current.length === 1 && current[0] === section(n), 'Expected active module ' + n);
    check(find('#cc-board .cc-turn').textContent.trim() === '', 'Unexpected text beneath the dice');
    check(find('#cc-announcement').textContent === 'Module ' + n + ' of 20. ' +
          section(n).querySelector('h2').textContent.trim() + '.', 'Unexpected module announcement');
    const dice = [...document.querySelectorAll('.cc-die')].filter(d => d.offsetWidth)
                    .map(d => Number(d.dataset.value));
    check(dice.length === Math.ceil(n / 6) &&
          dice.every(d => Number.isInteger(d) && d >= 1 && d <= 6) &&
          dice.reduce((sum, d) => sum + d, 0) === n,
          'Wrong dice for module ' + n + ' (' + dice.join(', ') + ')');
    layout();
  };
  const scrollToModule = n => {
    section(n).scrollIntoView({block:'start', behavior:'instant'});
    window.dispatchEvent(new Event('scroll'));
    position(n);
    if (innerWidth > 900 && n > 1) {
      const board = find('#cc-board').getBoundingClientRect();
      const page = find('.cc-board-page').getBoundingClientRect();
      const text = section(n).getBoundingClientRect();
      check(Math.abs(board.width / page.width - .25) < .04 && board.right <= text.left + 1 &&
            text.width >= .65 * page.width && board.top >= -1 && board.bottom <= innerHeight + 1,
            'Incorrect docked layout at module ' + n);
    }
  };
  try {
    const start = find('a.start[href="#roadmap"]');
    check(start?.offsetWidth, 'Missing roadmap start link');
    checkIntro();
    checkPromo();
    go(start.hash);
    check(/CyberCraft\s+roadmap/i.test(find('h1')?.innerText), 'Wrong roadmap heading');
    check(find('h1')?.getAttribute('aria-label') === 'CyberCraft Roadmap', 'Incorrect accessible title');
    check(document.querySelectorAll('#cc-board button[data-space]').length === 20,
          'Expected 20 board spaces');
    check(!find('#cc-piece'), 'The current space should be highlighted without a pawn');
    check(!find('#cc-roll,#cc-reset,#cc-car,.cc-track,.cc-surface,a[href="#track"]'),
          'Unexpected roll, reset or racetrack control');
    check(document.querySelectorAll('#cc-board-detail section.cc-stop').length === 20,
          'Expected all 20 modules on the page');
    position(1);
    overview();
    const roadmapTopics = new Map();
    for (let n = 1; n <= 20; n++) {
      check(space(n)?.offsetWidth && space(n).offsetHeight, 'Missing board space ' + n);
      check(section(n)?.querySelector('a.cc-open[href="#module/' + n + '"]')?.offsetWidth,
            'Missing module link ' + n);
      scrollToModule(n);
      checkLaps(section(n), n);
      roadmapTopics.set(n, topicLabels(section(n), n));
    }
    for (const n of [19,18,12,6,2,1]) scrollToModule(n);
    window.scrollTo(0, 0);
    window.dispatchEvent(new Event('scroll'));
    overview();
    space(1).focus({preventScroll:true});
    check(space(1).querySelector('.cc-hint').offsetWidth && space(1).querySelector('.cc-space-name').textContent === 'Computer Networks',
          'Focus should enlarge Computer Networks and show its preview');
    space(1).querySelector('.cc-hint').click();
    position(1);
    check(getComputedStyle(section(1)).visibility === 'visible', 'First step did not open its module');
    find('.cc-expand').click();
    overview();
    const query = find('#cc-find');
    check(query, 'Missing module and lap search');
    query.value = 'duplicate detection';
    query.dispatchEvent(new Event('input', {bubbles:true}));
    check(find('#cc-hits [data-jump="5"]')?.offsetWidth, 'Search did not find a programming topic');
    query.value = '20.8';
    query.dispatchEvent(new Event('input', {bubbles:true}));
    check(find('#cc-hits a[href^="#20.8/"]')?.offsetWidth, 'Missing search result for 20.8');
    layout();
    query.value = '';
    query.dispatchEvent(new Event('input', {bubbles:true}));
    space(7).click();
    position(7);
    go(section(7).querySelector('a.cc-lesson[href^="#7.2/"]').hash);
    check(find('.reading b')?.innerText.trim() === '7.2', 'Wrong board lap');
    go(find('.reader a[href="#roadmap"]').hash);
    position(7);
    for (const [n, labels] of roadmapTopics) {
      go('#module/' + n);
      const topics = topicLabels(find('.courseHead'), n);
      check(JSON.stringify(topics) === JSON.stringify(labels), 'Inconsistent topic list for module ' + n);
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
      ['#7.2/notes/1', '7.2', '.nBrand'],
      ['#20.8/cheat', '20.8', '.cc-tags'],
      ['#01.01/slides/1', '1.1', '.slideMeta'],
    ]) {
      go(hash);
      check(find('.reading b')?.innerText.trim() === id, 'Wrong reader ID for ' + hash);
      check(find('.reader a[href="#roadmap"]'), 'Missing roadmap link at ' + hash);
      const title = find('.reader ' + heading)?.innerText;
      check(title && !/\b(?:lap\s+0\d|0\d+\.\d+|\d+\.0\d+)\b/i.test(title),
            'Missing or padded lap title at ' + hash);
    }
    for (const n of [1,2,3,4,5,6,7,8,9,10,11]) {
      go('#1.1/slides/' + n);
      const page = find('#page .lesson');
      const title = page.querySelector('h1[aria-label]');
      check(title?.offsetWidth && page.querySelector('.lessonName path'), 'Missing lecture heading or wordmark ' + n);
      const link = '#1.1/notes/' + n;
      check(page.querySelector('.pairLink').hash === link && find('.tabs a[href="' + link + '"]'),
            'Mismatched lecture notes ' + n);
      if(n===1) check(page.querySelectorAll('.lessonMap li').length===4,'Missing opening diagram');
      if(n===11) check(page.querySelector('table.traceTable'), 'Missing case study');
      const rect=page.getBoundingClientRect();
      check(page.querySelector('.pageFoot').getBoundingClientRect().bottom<=rect.bottom+1 &&
            title.getBoundingClientRect().right<=rect.right+1, 'Clipped contents on slide '+n);
    }
    go('#1.1/notes/11');
    check(find('#paperNotes [data-sect="11"] a')?.hash==='#1.1/slides/11', 'Missing matching slide');
    check(find('#paperNotes .guideQR img')?.src.startsWith('data:image/png;base64,'), 'Missing QR');
    check(find('.nLecture')?.innerText.length > 3500 && !find('.nLecture .writing'), 'Expected full teaching notes');
    find('#wholeNotes').click();
    check(document.querySelectorAll('.nLecture').length===8 && find('.nEnd'), 'Incomplete chapter');
    go('#7.2/handout/2');
    check(location.hash==='#7.2/notes/3','Legacy handout should open matching notes');
    for (const module of [12,20,1]) {
      go('#module/' + module);
      go(find('a[href="#roadmap"]').hash);
      position(module);
    }
    go('#track');
    check(find('#cc-board')?.offsetWidth && !find('#cc-car'),
          'Old track link did not lead to the board');
    closeRoadmap?.();
    document.body.textContent = 'PASS ' + (innerWidth <= 600 ? 'phone' : 'desktop');
  } catch (error) { document.body.textContent = error.message; }
});
"""


class CyberCraftTests(unittest.TestCase):
    def test_board_assets(self):
        symbol = ElementTree.parse(SITE / "ajrak/cybercraft-symbol.svg")
        self.assertEqual(symbol.findtext("{http://www.w3.org/2000/svg}title"),
                         "CyberCraft CC")
        paths = ".//{http://www.w3.org/2000/svg}path"
        self.assertEqual(len(symbol.findall(paths)), 2)
        name = ElementTree.parse(SITE / "ajrak/cybercraft-logo.svg")
        self.assertEqual(len(name.findall(paths)), 10)
        root = SITE / "lecture-apps/cybercraft"
        html = (root / "index.html").read_text()
        for photo in ("asphalt.webp", "formula.webp", "islamabad.webp", "sectors.webp"):
            self.assertNotIn(photo, html, f"Obsolete racing photo still referenced: {photo}")

    def test_name_only_in_shared_navigation(self):
        for filename in ("index.html", "portfolio-header.html"):
            with self.subTest(filename=filename):
                html = (SITE / filename).read_text()
                tab = re.search(r'<a class="cybercraft-tab"[^>]*>(.*?)</a>', html, re.S)
                self.assertIsNotNone(tab)
                self.assertRegex(tab.group(1).strip(), r'^<img class="craft-wordmark" src="ajrak/cybercraft-logo\.svg[^"]*" alt="CyberCraft"[^>]*>$')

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
            name = Path("ajrak/cybercraft-logo.svg")
            shutil.copyfile(SITE / name, Path(tmp) / name)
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
