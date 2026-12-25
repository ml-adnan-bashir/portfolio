"""Exercise the CyberCraft introduction, roadmap, course pages and readers on phones and desktops."""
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
    check(tagline?.textContent === 'Forge your own path. Learn. Build. Innovate. Secure.', 'Incorrect tagline');
    const words = [...tagline.querySelectorAll('.cc-word')];
    check(words.map(el => el.textContent.replace(/[.,]/g, '').trim()).join(' ') ===
          'Forge your own path Learn Build Innovate Secure' && words.length === 8, 'Expected one reveal per tagline word');
    const colors = ['learn', 'build', 'innovate', 'secure'].map(word => getComputedStyle(find('.craft-' + word)).color);
    check(new Set(colors).size === 4, 'Expected distinct tagline colors');
    check(new Set(pair.map(el => getComputedStyle(el).fill)).size === 2, 'Expected both brand colors');
    check(!find('a[href^="#toolkit"]'), 'Unexpected home toolkit link');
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
    check(canvas.getAttribute('aria-label').endsWith('Designed with love by Adnan Bashir.'),
          'Missing accessible promo credit');
    seek.value = seek.max;
    seek.dispatchEvent(new Event('input'));
    check(find('#promo-time').textContent === '0:26 / 0:26' && /play/i.test(label()),
          'The promo should stop on its three-second credit');
    const {width, height} = canvas;
    const ctx = canvas.getContext('2d');
    const pixels = ctx.getImageData(0, Math.floor(height*.4), width, Math.ceil(height*.2)).data;
    const red = [], black = [];
    for (let i = 0; i < pixels.length; i += 4) {
      const [r, g, b] = pixels.subarray(i, i+3), x = (i/4) % width;
      if (r > 180 && g < 75 && b < 95) red.push(x);
      else if (Math.max(r, g, b) < 100) black.push(x);
    }
    check(pixels.slice(0, 4).every(c => c === 255) && red.length && black.length &&
          Math.min(...black) < Math.min(...red) && Math.max(...black) > Math.max(...red),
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
      check(lesson.offsetWidth && lesson.querySelector('b').textContent === 'Lap ' + (j+1) &&
            lesson.getAttribute('aria-label').startsWith('Lap ' + id + ' ·'),
            'Missing or padded number ' + id);
      check(lesson.hash.startsWith('#lap/' + id + '/'), 'Wrong destination for ' + id);
    });
  };
  const topicLabels = (container, n) => {
    const list = container?.querySelector(':scope > ul.cc-topics');
    check(list?.offsetWidth, 'Missing topic list for module ' + n);
    const items = [...list.querySelectorAll(':scope > li')];
    const labels = items.map(li => li.textContent.trim());
    check(labels.length >= 5 && labels.every(Boolean) && new Set(labels).size === labels.length,
          'Expected at least five distinct topic labels for module ' + n);
    check(items.every(li => li.offsetWidth && getComputedStyle(li).visibility === 'visible'),
          'Hidden topic in module ' + n);
    return labels;
  };
  const space = n => find('#cc-board button[data-space="' + n + '"]');
  const roadmapDescriptions = new Map();
  const overview = () => {
    const width = find('.cc-board-page').getBoundingClientRect().width;
    check(find('#cc-board').getBoundingClientRect().width >= width * .95, 'Overview is too narrow');
    const ribbon = find('#cc-board .cc-spiral');
    check(ribbon?.getBoundingClientRect().width && ribbon.querySelectorAll('path[data-band]').length === 20,
          'Expected one spiral section per module');
    // The winding pole is offset from the midpoint of the visible band.
    const bands = [...ribbon.querySelectorAll('path[data-band]')].map(e => e.getBoundingClientRect());
    const x = (Math.min(...bands.map(r => r.left)) + Math.max(...bands.map(r => r.right))) / 2;
    const y = (Math.min(...bands.map(r => r.top)) + Math.max(...bands.map(r => r.bottom))) / 2;
    check(!ribbon.querySelector('circle'), 'No decorative rings around the track or flaps');
    const digits = find('#cc-place').getBoundingClientRect();
    check(Math.hypot(x - digits.x - digits.width/2, y - digits.y - digits.height/2) < 1,
          'Split-flap digits should be centered on the visible track');
    const radii = [];
    let angle = 0, turns = 0;
    for (let n = 1; n <= 20; n++) {
      const r = space(n).getBoundingClientRect();
      const dx = r.x + r.width/2 - x, dy = r.y + r.height/2 - y;
      const next = Math.atan2(dy, dx);
      if (n > 1) {
        const increment = (next - angle + 2*Math.PI) % (2*Math.PI);
        check(increment > 0 && increment < Math.PI/2, 'Spiral order at module ' + n);
        turns += increment;
      }
      angle = next;
      radii.push(Math.hypot(dx, dy));
      check(radii.at(-1) > digits.width/2 + r.width/2, 'Module overlaps counter ' + n);
    }
    check(turns > 3*Math.PI && Math.max(...radii.slice(-5)) < Math.min(...radii.slice(0,5)),
          'Expected a spiral ending inside the first turn');
    const colors = ['#9f3746','#c2603c','#db9b37','#32837c','#174e48'];
    const zone = el => getComputedStyle(el).getPropertyValue('--zone').trim().toLowerCase();
    for (let n = 1; n <= 20; n++) {
      const name = find('.cc-entry[data-entry="' + n + '"] span');
      space(n).dispatchEvent(new PointerEvent('pointerenter',{pointerType:'mouse'}));
      const summary=find('.cc-readout p').textContent;
      check(summary.length>20 && summary.endsWith('.') && !summary.includes(' · '),'Missing course summary '+n);
      roadmapDescriptions.set(n,summary);
      if(n>5){
        check(name?.offsetWidth && find('.cc-readout h2').textContent===name.textContent &&
              find('#cc-progress-label').textContent.includes('Coming soon') &&
              space(n).getAttribute('aria-label').includes('Coming soon') &&
              !find('.cc-pathlinks a[href]') && !find('.cc-chapter'), 'Unreleased module preview '+n);
        continue;
      }
      const full = space(n).getAttribute('aria-label').split(' · ')[1];
      check(name?.getBoundingClientRect().width && name.textContent.trim() &&
            name.textContent.length <= 25 && space(n).getAttribute('aria-label').includes(full),
            'Missing short label or full module name ' + n);
      check(find('.cc-readout h2').textContent === name.textContent &&
            find('.cc-pathlinks a[href="#module/' + n + '/practice"]') && !find('a[href^="#toolkit"]'), 'Incorrect hover preview at ' + n);
      check(zone(space(n)) === colors[Math.floor((n-1)/4)],
            'Incorrect board or module color ' + n);
    }
  };
  const position = n => {
    const selected = document.querySelectorAll('#cc-board button[aria-current="step"]');
    check(selected.length === 1 && selected[0] === space(n), 'Expected board space ' + n);
    check(!find('.cc-course,.cc-lap-list,.cc-stop,#cc-board-detail,#practice'), 'Course content on roadmap');
    check(find('#cc-announcement').textContent.startsWith('Module ' + n + ' of 20.'), 'Wrong announcement');
    const digits = [...document.querySelectorAll('#cc-place .cc-digit')];
    check(digits.map(el=>el.dataset.value).join('') === String(n).padStart(2, '0') &&
          digits.every(el=>el.querySelector('.top') && el.querySelector('.bottom')),
          'Wrong split-flap number for ' + n);
    layout();
  };
  const coursePage = n => {
    check(document.querySelectorAll('.cc-chapter').length===1 &&
          find('.cc-chapter').dataset.module===String(n) && !find('.cc-directory,.cc-board-page'),
          'Expected just one course at ' + n);
    check(space(n)?.getAttribute('aria-current')==='page' &&
          document.querySelectorAll('.cc-side .cc-space').length===20,'Missing course map '+n);
    if(innerWidth<=740) {
      check(!find('.cc-side #cc-board').offsetWidth,'Phone map must start closed');
      find('#cc-toggle-map').click();
      check(space(n).offsetWidth,'Map button did not reveal the spiral');
    } else {
      const map=find('.cc-side').getBoundingClientRect();
      const content=find('.cc-chapter').getBoundingClientRect();
      check(map.right<=content.left && map.width<content.width, 'Map must be on the left');
    }
    layout();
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
    check(document.querySelectorAll('.cc-entry').length===20,'Expected 20 course names');
    position(1);
    overview();
    window.scrollTo(0,document.documentElement.scrollHeight);
    window.dispatchEvent(new Event('scroll'));
    check(find('.cc-directory').offsetWidth && !find('.cc-course'), 'Scrolling changed the view');
    for (let n=1;n<=20;n++) {
      const target=n%2?space(n):find('.cc-entry[data-entry="'+n+'"]');
      target.click();
      check(location.hash==='#module/'+n, 'Wrong course destination '+n);
      go(location.hash);
      coursePage(n);
      check(find('.cc-chapter .cc-plan')?.textContent===roadmapDescriptions.get(n),'Summary differs at '+n);
      topicLabels(find(n<=5?'.courseHead':'.cc-wait'),n);
      if(n<=5)checkLaps(find('.cc-chapter'),n);
      else check(find('.cc-wait p').textContent==='Coming soon', 'Unexpected material '+n);
      space(n===20?1:n+1).click();
      check(location.hash==='#module/'+(n===20?1:n+1),'Broken sidebar navigation');
      go('#roadmap');
      position(n);
    }
    for (const [n,title] of [[1,'CyberMath'],[2,'Computer Networks'],[15,'DFIR'],[16,'Malware Analysis'],[18,'Threat Intelligence'],[19,'AI for Security'],[20,'AI & Cyber Governance']]) {
      check(find('.cc-entry[data-entry="'+n+'"] span')?.textContent===title, 'Wrong course at '+n);
    }
    go('#module/20');
    check(location.hash==='#module/20' && find('.cc-wait h1').textContent==='AI & Cyber Governance' && find('.cc-case'),'Governance page');
    go('#roadmap');
    const query = find('#cc-find');
    for(const [q,n] of [['AI Governance',20],['Cyber Governance',20],['AI for Security',19],['Threat Intelligence',18],['Security Architecture',11],['Secure coding',10],['Web & API Security',10],['Digital Forensics',15],['Incident Response',15],['Convolution',1]]){
      query.value=q;
      query.dispatchEvent(new Event('input'));
      check(find('#cc-hits a[href="#module/'+n+'"]'), 'Missing course for '+q);
    }
    check(query, 'Missing module and lap search');
    query.value = 'Python Automation';
    query.dispatchEvent(new Event('input', {bubbles:true}));
    check(find('#cc-hits a[href="#module/6"]')?.textContent.includes('Coming soon'), 'Missing availability in search');
    query.value = '20.8';
    query.dispatchEvent(new Event('input', {bubbles:true}));
    check(!find('#cc-hits a[href^="#lap/20.8/"]') && find('#cc-hits').textContent.includes('Coming soon'), 'Unreleased lap in search');
    layout();
    query.value = '';
    query.dispatchEvent(new Event('input', {bubbles:true}));
    query.value='Reverse Engineering';
    query.dispatchEvent(new Event('input'));
    check(find('#cc-hits a[href="#module/16"]')?.textContent.includes('Malware Analysis'),'Missing topic search');
    go('#module/5');
    const done=find('.cc-lap-row input');
    done.click();
    go(find('a.cc-lesson[href^="#lap/5.2/"]').hash);
    check(find('.reading b')?.innerText.trim() === '5.2', 'Wrong course lap');
    go(find('.reader a[href="#roadmap"]').hash);
    position(5);
    go('#module/5');
    check(find('.cc-lap-row input').checked, 'Progress lost on returning');
    find('.cc-lap-row input').click();
    for (const hash of ['#module/6','#course/07','#module/9/practice','#7.2/slides/1',
                        '#12.6/handout/1','#06.01/notes/2','#20.8/cheat']){
      go(hash);
      check(find('.cc-wait p')?.textContent==='Coming soon' && find('.cc-wait a[href="#roadmap"]') &&
            !find('.reader,.kit-module,.theory,#practice'), 'Unreleased material at '+hash);
    }
    for (let n=1;n<=5;n++) {
      go('#module/' + n);
      check(find('.cc-lap-list') && !find('#practice,.cc-study') &&
            find('.parts a[href="#module/' + n + '/practice"]') && !find('a[href^="#toolkit"]'),
            'Expected course navigation for module ' + n);
    }
    for (const hash of ['#toolkit', '#toolkit/1', '#toolkit/python', '#toolkit/12']) {
      go(hash);
      check(find('.introGo') && !find('.kit-page, a[href^="#toolkit"]'), 'Retired toolkit route at ' + hash);
    }
    go('#module/1/guide');
  check(document.querySelectorAll('.cc-study article').length===8,'Missing CyberMath theory');
  go('#module/1/practice');
  check(document.querySelectorAll('form[data-cmath]').length===8,'Missing CyberMath labs');
  go('#lap/1.8/slides/1');
  check(find('.reading b')?.innerText.trim()==='1.8' && find('.reading').innerText.toLowerCase().includes('convolution'),'Missing convolution slides');
  for (const hash of ['#module/2', '#course/02']) {
      go(hash);
      checkLaps(find('.cc-chapter'),2);
      go('#module/2/guide');
      const entries = document.querySelectorAll('.cc-study article');
      check(entries.length === 8 && find('.cc-study summary small')?.textContent.trim() === 'Lap 1',
            'Incorrect module contents at ' + hash);
      check(find('a[href="#roadmap"]') && find('.cc-study a[href="#lap/2.1/slides/1"]'),
            'Missing module navigation at ' + hash);
      go('#module/2/practice');
      check(document.querySelectorAll('.nlUnit:not([hidden])').length===1,'Expected one lab unit');
      check(document.querySelectorAll('#practice .nlActivity').length === 22 &&
            document.querySelectorAll('#practice .nlWidget').length === 9, 'Missing networking labs');
    }
    go('#module/4/guide');
    check(document.querySelectorAll('.cc-study article').length===8, 'Missing security theory');
    go('#module/4/practice');
    check(document.querySelectorAll('#practice .nlActivity').length===16,'Missing security labs');
    go('#module/4/lab/2');
    check(find('#nl-lab-2')?.open, 'Security deep link did not open');
    go('#lap/4.1/notes/1');
    find('#wholeNotes').click();
    check(document.querySelectorAll('.nLecture').length===8 &&
          document.querySelectorAll('.nLecture .netLine').length===40 &&
          find('.nLecture .nBrand').textContent.includes('Network Security'), 'Incomplete security notes');
    go('#module/2/lab/2');
    check(find('#nl-lab-2')?.open, 'Deep link to lab 2 did not open it');
    for (const [hash, id, heading] of [
      ['#lap/2.1/slides/1', '2.1', '.slideMeta'],
      ['#lap/4.2/notes/1', '4.2', '.nBrand'],
      ['#lap/5.8/cheat', '5.8', '.cc-tags'],
      ['#01.01/slides/1', '2.1', '.slideMeta'],
    ]) {
      go(hash);
      check(find('.reading b')?.innerText.trim() === id, 'Wrong reader ID for ' + hash);
      check(find('.reader a[href="#roadmap"]'), 'Missing roadmap link at ' + hash);
      const title = find('.reader ' + heading)?.innerText;
      check(title && !/\b(?:lap\s+0\d|0\d+\.\d+|\d+\.0\d+)\b/i.test(title),
            'Missing or padded lap title at ' + hash);
    }
    for (let n=1; n<=6; n++) {
      go('#lap/2.1/slides/' + n);
      check(find('#page .pairLink')?.hash === '#lap/2.1/notes/' + n, 'Missing network note link ' + n);
      if (n===1) check(document.querySelectorAll('.netList a').length===5, 'Missing foundation topics');
      else check(find('.netLine')?.offsetWidth, 'Missing network diagram ' + n);
    }
    go('#lap/2.1/notes/6');
    check(find('#paperNotes [data-sect="6"] a')?.hash === '#lap/2.1/slides/6', 'Missing network slide');
    find('#wholeNotes').click();
    check(document.querySelectorAll('.nLecture').length===8 &&
          document.querySelectorAll('.nLecture .netLine').length===40, 'Incomplete network notes');
    for (const n of [1,2,3,4,5,6,7,8,9,10,11]) {
      go('#lap/3.1/slides/' + n);
      const page = find('#page .lesson');
      const title = page.querySelector('h1[aria-label]');
      check(title?.offsetWidth && page.querySelector('.lessonName path'), 'Missing lecture heading or wordmark ' + n);
      const link = '#lap/3.1/notes/' + n;
      check(page.querySelector('.pairLink').hash === link && find('.tabs a[href="' + link + '"]'),
            'Mismatched lecture notes ' + n);
      if(n===1) check(page.querySelectorAll('.lessonMap li').length===4,'Missing opening diagram');
      if(n===11) check(page.querySelector('table.traceTable'), 'Missing case study');
      const rect=page.getBoundingClientRect();
      check(page.querySelector('.pageFoot').getBoundingClientRect().bottom<=rect.bottom+1 &&
            title.getBoundingClientRect().right<=rect.right+1, 'Clipped contents on slide '+n);
    }
    go('#lap/3.1/notes/11');
    check(find('#paperNotes [data-sect="11"] a')?.hash==='#lap/3.1/slides/11', 'Missing matching slide');
    check(find('#paperNotes .guideQR img')?.src.startsWith('data:image/png;base64,'), 'Missing QR');
    check(find('.nLecture')?.innerText.length > 3500 && !find('.nLecture .writing'), 'Expected full teaching notes');
    find('#wholeNotes').click();
    check(document.querySelectorAll('.nLecture').length===8 && find('.nEnd'), 'Incomplete chapter');
    go('#lap/4.2/handout/2');
    check(location.hash==='#lap/4.2/notes/3','Legacy handout should open matching notes');
    for (const module of [3,4,1]) {
      go('#module/' + module);
      go(find('a[href="#roadmap"]').hash);
      position(module);
    }
    go('#track');
    check(find('#cc-board')?.offsetWidth && !find('#cc-car'),
          'Old track link did not lead to the board');
    closeRoadmap?.();
    window.removeEventListener('hashchange',display);
    document.body.textContent = 'PASS ' + (innerWidth <= 600 ? 'phone' : 'desktop');
  } catch (error) { window.removeEventListener('hashchange',display); document.body.textContent = error.message; }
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
