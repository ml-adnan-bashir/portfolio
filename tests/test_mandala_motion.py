"""Check the shared mandala at phone and desktop widths without loading analytics."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SITE = Path(os.environ.get("PORTFOLIO_SITE", Path(__file__).resolve().parents[1] / "site"))
CHROME = shutil.which("google-chrome") or shutil.which("chromium")

# Sample the actual animation at known times, independent of the machine's speed.
CHECK = """
(() => {
  const disc = document.querySelector('.mandala-stage');
  const box = () => disc.getBoundingClientRect();
  const check = (ok, message) => { if (!ok) throw Error(message) };
  const same = (a,b) => ['x','y','width','height'].every(k => Math.abs(a[k]-b[k]) < 1);
  const go = id => { location.hash=id; route(); };
  const signature = document.querySelector('.signature');
  const sampleName = progress => {
    const move = signature.getAnimations()[0];
    check(move, 'Missing signature motion');
    move.pause();
    move.currentTime = move.effect.getTiming().duration * progress;
    return signature.getBoundingClientRect();
  };
  const sample = progress => {
    const move = disc.getAnimations()[0];
    check(move, 'Missing movement');
    move.pause();
    move.currentTime = progress * move.effect.getTiming().duration;
    check(document.documentElement.scrollWidth <= innerWidth, 'Horizontal overflow');
    return box();
  };
  try {
    const home = box();
    check(!disc.getAnimations().length, 'Animated on first load');
    go('handouts');
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      check(!disc.getAnimations().length && box().right > innerWidth, 'Motion not reduced');
      go('home');
      check(!disc.getAnimations().length && same(home,box()), 'Motion returning Home');
      document.body.textContent = 'PASS reduced';
      return;
    }
    check(same(home,sample(0)), 'Jump leaving Home');
    const midway = sample(.4);
    check(midway.x > home.x && midway.y < home.y, 'Did not glide up and right');
    check(getComputedStyle(disc.parentElement).overflow === 'visible', 'Cropped too early');
    go('home');
    check(same(midway,sample(0)), 'Jump reversing direction');
    check(same(home,sample(1)), 'Missed Home');
    go('research-apps');
    const corner = sample(1);
    check(corner.right > innerWidth && corner.top < home.top, 'Missed corner');
    go('handouts');
    check(same(corner,box()), 'Corner moved between short and scrolling sections');
    go('home');
    check(same(corner,sample(0)) && same(home,sample(1)), 'Jump returning Home');
    const top = signature.getBoundingClientRect();
    go('about');
    check(same(top,sampleName(0)), 'Signature jumped on the way down');
    const mid = sampleName(.35);
    check(mid.top > top.top, 'Signature did not travel down');
    go('home');
    check(same(mid,sampleName(0)), 'Signature jumped on reversal');
    check(same(top,sampleName(1)), 'Signature missed the header');
    go('about');
    const end = sampleName(1);
    settleSignature();
    check(same(end,signature.getBoundingClientRect()), 'Signature moved on landing');
    check(signature.closest('h1') && document.querySelector('header .brand').inert,
          'Signature did not become the About heading');
    go('research');
    check(same(top,sampleName(1)), 'Signature missed the header on Research');
    document.body.textContent = 'PASS ' + (innerWidth <= 600 ? 'phone' : 'desktop');
  } catch (error) { document.body.textContent = error.message; }
})();
"""


@unittest.skipUnless(CHROME, "Chrome or Chromium is required for layout measurements")
class MandalaMotionTests(unittest.TestCase):
    def test_navigation(self):
        html = (SITE / "index.html").read_text()
        css = (SITE / "ajrak/portfolio.css").read_text()
        js = (SITE / "ajrak/portfolio.js").read_text()
        # Use the real layout, with only local, inline styles and scripts.
        html = html.replace('<head>', """<head><meta http-equiv="Content-Security-Policy"
            content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">""")
        html = re.sub(r'<link rel="stylesheet"[^>]*>', lambda _: f"<style>{css}</style>", html)
        html = html.split('<script data-portfolio-type')[0] + f"<script>{js}</script><script>{CHECK}</script>"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "motion.html"
            path.write_text(html)
            for width, layout in [(390, "phone"), (1364, "desktop"), (390, "reduced")]:
                with self.subTest(layout=layout):
                    flags = ["--force-prefers-reduced-motion"] if layout == "reduced" else []
                    result = subprocess.run([
                        CHROME, "--headless", "--disable-background-networking", *flags,
                        f"--user-data-dir={tmp}/{layout}", f"--window-size={width},900",
                        "--dump-dom", path.as_uri()
                    ], capture_output=True, text=True, timeout=25)
                    if result.returncode == 127:
                        self.skipTest("Browser executable missing")
                    self.assertEqual(result.returncode, 0, result.stderr[-800:])
                    self.assertIn(f">PASS {layout}</body>", result.stdout[-300:], result.stdout[-300:])
