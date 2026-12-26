"""Check the published portfolio layout and shelf filters without contacting analytics."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SITE = Path(os.environ.get("PORTFOLIO_SITE", Path(__file__).resolve().parents[1] / "site"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")

CHECK = """
(() => {
  const all = selector => [...document.querySelectorAll(selector)];
  const check = (condition, reason) => { if (!condition) throw Error(reason) };
  const go = id => {
    location.hash = id;
    route();
    check(document.querySelector('.page.active')?.id === id, 'Missing page ' + id);
    check(document.documentElement.scrollWidth <= innerWidth, 'Overflow on ' + id);
  };
  try {
    const tabs = all('header nav a[href^="#"]');
    check(tabs.map(a => a.textContent.trim()).join('|') ===
          'Home|App Store|Reading Room|Research|Teaching|About', 'Wrong tabs');
    check(!document.querySelector('header .arrange-tabs, .tab-editor'), 'Public tab editor');
    check(!/Digital Systems Lab|CF212/i.test(document.getElementById('teaching').textContent),
          'Unlisted course on teaching page');
    const brand = document.querySelector('header .brand');
    const signature = brand.querySelector('.signature');
    const size = element => parseFloat(getComputedStyle(element).fontSize);
    check(size(document.body) === 18, 'Expected 18px body text');
    const menu = document.querySelector('.menu-toggle');
    if(innerWidth<=720){
      check(menu.offsetWidth && tabs.every(a=>!a.offsetWidth),'Mobile menu should start closed');
      menu.click();
      check(tabs.every(a=>a.offsetWidth && a.getBoundingClientRect().right<=innerWidth),'Missing mobile tab');
      check(tabs[0].offsetTop===tabs[1].offsetTop && tabs[2].offsetTop>tabs[0].offsetTop,'Expected two menu columns');
      menu.click();
    }else{
    const rects = tabs.map(a => a.getBoundingClientRect());
    check(rects.every((r,i) => r.left === rects[0].left && r.right <= document.querySelector('main').getBoundingClientRect().left &&
      (!i || r.top >= rects[i-1].bottom)), 'Navigation must form a single left column');
    }
    check(signature.textContent === 'Adnan Bashir', 'Unexpected signature');
    check(brand.hash === '#home', 'Lost signature home link');
    for (const a of tabs) {
      const section = a.hash.slice(1);
      go(section);
      const heading = document.querySelector('.intro[data-section] h1');
      check(heading.getBoundingClientRect().right <= innerWidth && size(heading) <= 3.7 * size(document.body) + .01,
            'Oversize heading on ' + section);
      check(a.getAttribute('aria-current') === 'page', 'Missing current section ' + section);
      check(all('.signature').length === 1, 'Repeated signature on ' + section);
      if (section === 'about') {
        check(brand.inert && !brand.textContent && heading.contains(signature),
              'Name should move into the About heading');
        check(!signature.getAnimations().length, 'Motion should be reduced');
        for (const item of all('#about .aff-card')) {
          const logo = item.querySelector('.aff-logo img')?.getBoundingClientRect();
          const words = item.querySelector('.aff-words').getBoundingClientRect();
          if (logo) check(logo.bottom <= words.top || logo.right <= words.left, 'Affiliation logo overlaps text');
        }
        check(getComputedStyle(signature).fontFamily.includes('Alex Brush'), 'Signature font lost');
      } else check(!brand.inert && brand.contains(signature), 'Missing signature on ' + section);
    }
    go('home');
    check(brand.contains(signature) && !brand.inert, 'Signature did not return');
    const craft = document.querySelector('header nav .cybercraft-tab');
    const feature = document.querySelector('#home #featured-campus');
    const oth = document.querySelector('header nav .on-house-tab');
    check(oth?.href.endsWith('/on-the-house/index.html') && oth.getBoundingClientRect().right <= innerWidth, 'On the House navigation');
    check(oth.querySelector('img[alt="On the House"][src$="oth-symbol.svg"]') && oth.getAttribute('aria-label') === 'On the House' && !oth.textContent.trim(), 'Expected compact, accessible On the House mark');
    check(craft?.href.endsWith('/cybercraft/index.html') && craft.href === feature?.href, 'CyberCraft navigation');
    check(craft.querySelector('img[alt="CyberCraft"]') && craft.offsetWidth > 90, 'Missing CyberCraft wordmark');
    check(!all('#lecture-apps a,#apps a,#all-projects a').some(a => a.href.includes('cybercraft')), 'Duplicate course tile');
    check(craft.getBoundingClientRect().right <= innerWidth, 'CyberCraft overflows the header');
    const toolkit = craft.nextElementSibling;
    check(toolkit?.getAttribute('href') === 'toolkit/index.html' &&
          toolkit.querySelector('img[alt="CC Toolkit"][src^="ajrak/toolkit.svg"]') &&
          toolkit.getBoundingClientRect().left >= craft.getBoundingClientRect().right &&
          toolkit.getBoundingClientRect().right <= innerWidth, 'CC Toolkit tab beside CyberCraft');
    check(oth.nextElementSibling === craft && craft.nextElementSibling === toolkit &&
          oth.getBoundingClientRect().right <= craft.getBoundingClientRect().left, 'Expected OTH, CyberCraft, CC Toolkit in that order');
    const daily = document.getElementById('daily');
    const dailySource = all('#all-projects .grid a.tile').find(a => a.href === daily.href);
    check(all('#home .tile').length === 3 && feature.nextElementSibling.href === oth.href &&
          feature.nextElementSibling.nextElementSibling === daily, 'Wrong featured apps');
    check(dailySource && dailySource.querySelector('strong').textContent === daily.querySelector('strong').textContent,
          'Missing daily App Store selection');
    const boxes = all('#home .featured .tile').map(a=>a.getBoundingClientRect());
    check(innerWidth <= 720 ? boxes[1].top >= boxes[0].bottom :
          innerWidth <= 1050 ? boxes[1].top === boxes[0].top && boxes[2].top >= boxes[0].bottom :
          boxes.every(b => Math.abs(b.top-boxes[0].top)<1), 'Featured row does not fit');
    const signatureRect = brand.getBoundingClientRect();
    const craftRect = craft.getBoundingClientRect();
    check(signatureRect.right <= craftRect.left || signatureRect.bottom <= craftRect.top, 'Overlapping header brands');
    const collate = new Intl.Collator('en', {sensitivity:'base', numeric:true});
    const sorts = all('.upload-sort');
    for (const sort of sorts) {
      const page = sort.closest('.page');
      check(sort.value === (['apps','research-apps','lecture-apps','misc-apps','all-projects'].includes(page.id) ? 'az' : 'newest'), 'Unexpected default sort for ' + page.id);
      for (const mode of ['newest', 'oldest', 'az', 'za', 'newest']) {
        sort.value = mode;
        sort.dispatchEvent(new Event('change'));
        for (const grid of page.querySelectorAll('.grid,.shelf-grid,.research-pdfs')) {
          const cards = [...grid.children];
          const title = c => c.querySelector('strong').textContent;
          const rank = c => page.id === 'research'
            ? Number(c.dataset.publicationYear)
            : Number(mode === 'oldest' && c.dataset.oldest || c.dataset.uploadRank);
          cards.slice(1).forEach((card, i) => {
            const prev = cards[i];
            if (mode === 'newest' || mode === 'oldest') {
              if (rank(card)) check(mode === 'newest' ? rank(prev) >= rank(card) : rank(prev) <= rank(card),
                                    'Incorrect date order on ' + page.id);
            } else check(collate.compare(title(prev),title(card)) * (mode === 'az' ? 1 : -1) <= 0,
                         'Incorrect alphabetical order on ' + page.id);
          });
        }
      }
    }
    check(!document.querySelector('footer .colophon') && document.querySelector('footer #portfolio-credit'),
          'Keep the credit without a second homepage title');
    check(document.getElementById('visit-counter'), 'Lost visit counter');
    const checkCards = selector => {
      const cards = all(selector);
      for (const card of cards) {
        const title = card.querySelector('strong');
        const preview = card.querySelector('.pdf-preview');
        check(title?.textContent.trim() && preview?.firstElementChild, 'Incomplete PDF card');
        check(title.getBoundingClientRect().bottom <= preview.getBoundingClientRect().top + 1,
              'PDF title overlaps preview');
        check(card.querySelector('a[download]')?.href === card.querySelector('a').href,
              'Mismatched download');
      }
    };
    go('research');
    checkCards('#research .research-paper');
    const years = all('#research .research-paper').map(p => Number(p.dataset.publicationYear));
    check(years.every((year,i) => year >= 0 && (!i || years[i-1] >= year)), 'Publication years out of order');
    check(all('.intro .research-summary p').length === 1 && all('.intro .research-summary strong').length === 3, 'Missing concise research summary');
    const diagram = document.querySelector('#research .rm-original');
    const preview = diagram?.querySelector('img[alt]');
    check(diagram?.pathname.endsWith('/segstream-notebook.svg') &&
          preview?.alt.trim() && preview.src === diagram.href,
          'Research visual and full image must link to the same version');
    check(document.querySelector('#research [data-view="segstream"][aria-pressed="true"]') &&
          document.querySelector('#research [data-view="overview"]')?.dataset.image.startsWith('ajrak/research-notebook.png'),
          'Show SegStream first and retain the full research overview');
    check(all('#research #papers a').every(a => a.pathname.toLowerCase().endsWith('.pdf')),
          'Non-PDF link in Research');
    for (const path of ['papers','publications','research/papers','research/mathematics']) {
      location.hash = path;
      route();
      check(document.querySelector('.page.active')?.id === 'research', 'Lost link ' + path);
    }
    check(!document.querySelector('#teaching .shelf-card, #teaching a[href*=".pdf" i]') &&
          !/teaching resources/i.test(document.getElementById('teaching').textContent),
          'Teaching contains resources');
    go('teaching');
    for (const row of all('#teaching .course-row')) {
      check(row.offsetWidth === row.closest('.term').querySelector('h3').offsetWidth,
            'Course width differs from its semester heading');
    }
    const groups = ['research-apps', 'lecture-apps', 'misc-apps'];
    const links = all('#apps a').map(a => a.hash);
    for (const id of groups) check(links.includes('#' + id), 'No Apps link to ' + id);
    for (const id of [...groups, 'all-projects']) {
      go(id);
      check(tabs[1].getAttribute('aria-current') === 'page', 'Inactive Apps tab on ' + id);
      for (const label of all('#' + id + ' .tile :is(strong,small)')) {
        const tile = label.closest('.tile').getBoundingClientRect();
        const rect = label.getBoundingClientRect();
        check(rect.right <= tile.right + 1 && rect.bottom <= tile.bottom + 1,
              'Clipped app title on ' + label.textContent);
      }
    }
    go('apps');
    const landing = all('#apps .app-collections .tile');
    check(landing.length === 3, 'Missing App Store landing collections');
    for(const tile of landing){
      const icon=getComputedStyle(tile,'::before');
      check(icon.backgroundImage.includes('objects/still.webp') && tile.dataset.object && getComputedStyle(tile.querySelector('.app-icon')).display === 'none','Missing collection artwork');
    }
    go('all-projects');
    const artwork = all('#all-projects .grid .tile').filter(a => a.dataset.object);
    check(artwork.length >= 29, 'App artwork missing');
    check(new Set(artwork.map(a=>a.dataset.object)).size === artwork.length, 'Repeated object');
    check(daily.dataset.object === dailySource.dataset.object, 'Wrong daily artwork');
    for (const tile of artwork) {
      const icon = getComputedStyle(tile, '::before');
      const href = tile.getAttribute('href');
      const expected = href === 'striker-5/index.html' ? 'five-3d.svg' :
          'objects/still.webp';
      check(icon.backgroundImage.includes(expected) && parseFloat(icon.width) >= 56 &&
            getComputedStyle(tile.querySelector('.app-icon')).display === 'none', 'Missing 3D icon for ' + tile.href);
      check(icon.animationName === 'none' && !tile.style.getPropertyValue('--turntable'), 'Icons must honor reduced motion');
    }
    const ball = artwork.find(a => a.getAttribute('href') === 'striker-5/index.html');
    check(ball && getComputedStyle(ball, '::before').backgroundImage.includes('five-3d.svg'), 'Use the original snooker ball');
    for (const id of ['research-apps','lecture-apps','misc-apps']) {
      go(id);
      for (const tile of all('#' + id + ' .grid .tile')) {
        const source = artwork.find(a=>a.href===tile.href);
        if (source) check(tile.dataset.object === source.dataset.object && getComputedStyle(tile, '::before').backgroundPosition === getComputedStyle(source, '::before').backgroundPosition, 'Artwork differs across collections');
      }
    }
    go('handouts');
    checkCards('#handouts .shelf-card');
    const cards = all('#handouts .shelf-card');
    const featured = all('#home .shelf-card');
    const pdf = card => card.querySelector('.shelf-open').href;
    check(featured.length <= 1 && featured.every(f => cards.some(c => pdf(c) === pdf(f))),
          'Invalid Home showcase');
    if (cards.length) {
      const search = document.getElementById('shelf-search');
      const visible = card => card.getClientRects().length > 0;
      const category = cards[0].dataset.category;
      const button = all('#handouts button[data-filter]').find(b => b.dataset.filter === category);
      check(category && button && search, 'Missing shelf controls');
      const type = value => { search.value = value; search.dispatchEvent(new Event('input', {bubbles:true})) };
      for (const credit of ['Bashir Benchmark','ADNAN BASHIR']) {
        type(credit);
        check(cards.filter(c => c.querySelector('.pdf-credit')?.textContent === credit).every(visible),
              'Could not find ' + credit);
      }
      type('');
      button.click();
      const order = document.querySelector('#handouts .upload-sort');
      order.value = 'za';
      order.dispatchEvent(new Event('change'));
      check(cards.every(c => visible(c) === (c.dataset.category === category)), 'Wrong category');
      type('noMatchingDocument' + Date.now());
      check(!cards.some(visible), 'Search did not hide unmatched PDFs');
      type(cards[0].querySelector('strong').textContent);
      check(visible(cards[0]), 'PDF title search failed');
      type('');
      check(cards.every(c => visible(c) === (c.dataset.category === category)), 'Lost category');
    }
    document.body.textContent = 'PASS ' + (innerWidth <= 720 ? 'phone' : innerWidth <= 1050 ? 'tablet' : 'desktop');
  } catch (error) { document.body.textContent = error.message; }
})();
"""


@unittest.skipUnless(CHROME, "Chrome or Chromium is required for layout measurements")
class PortfolioNavigationTests(unittest.TestCase):
    def test_pages(self):
        css = (SITE / "ajrak/portfolio.css").read_text()
        objects = SITE / "ajrak/objects"
        self.assertTrue((objects / "still.webp").is_file())
        self.assertIn('url("objects/still.webp")', css)
        registry = (SITE / "ajrak/portfolio.js").read_text().split("const artwork = new Map([", 1)[1].split("].map(", 1)[0]
        names = re.findall(r"\['[^']+', '([a-z]+)'\]", registry)
        self.assertGreaterEqual(len(set(names)), 32)
        for name in set(names) - {"striker"}:
            with (objects / f"{name}.webp").open("rb") as model:
                self.assertIn(b"ANIM", model.read(64), name)
        self.assertNotIn("has-live-orb", css)
        self.assertIn("<animate ", (SITE / "striker-5/five-3d.svg").read_text())
        js = (SITE / "ajrak/portfolio.js").read_text()
        html = (SITE / "index.html").read_text().split("<script data-portfolio-type")[0]
        html = html.replace("<head>", """<head><meta http-equiv="Content-Security-Policy"
            content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">""")
        html = re.sub(r'<link rel="stylesheet"[^>]*>', lambda _: f"<style>{css}</style>", html)
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "navigation.html"
            page.write_text(html + f"<script>{js}</script><script>{CHECK}</script>")
            for width, layout in [(390, "phone"), (820, "tablet"), (1364, "desktop")]:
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
