"""Check tracker coverage in the final publication artifact, not only source files."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import re
import sys

ORIGIN = "https://ml-adnan-bashir.github.io"
TRACKER = "/portfolio/site/page-visits.js"
EXCLUDED = {"site/analytics.html", "site/portfolio-header.html"}


class Page(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.sources = []
        self.redirect = False
        self.template = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "template":
            self.template += 1
        if self.template:
            return
        if tag == "base" and attrs.get("href"):
            self.url = urljoin(self.url, attrs["href"])
        if tag == "script" and attrs.get("src"):
            self.sources.append(attrs["src"])
        if tag == "meta" and (attrs.get("http-equiv") or "").lower() == "refresh":
            self.redirect |= bool(re.match(r"\s*0(?:\.0*)?\s*;\s*url\s*=", attrs.get("content") or "", re.I))

    def handle_endtag(self, tag):
        if tag == "template":
            self.template = max(0, self.template - 1)


def check(root):
    tracked = redirects = excluded = 0
    missing = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.suffix.lower() not in {".html", ".htm"}:
            continue
        rel = path.relative_to(root).as_posix()
        if rel in EXCLUDED:
            excluded += 1
            continue
        page = Page(ORIGIN + "/portfolio/" + rel)
        html = path.read_bytes().decode("latin-1")
        if rel.startswith("site/on-the-house/") and "connect-src" in html and "https://portfolio-visit-reports.ml-adnan-bashir.chatgpt.site/collect" not in html:
            missing.append(rel + " (collector blocked by CSP)")
        page.feed(html)
        page.close()
        if page.redirect:
            redirects += 1
            continue
        if any(urlsplit(urljoin(page.url, src))._replace(query="", fragment="").geturl() == ORIGIN + TRACKER for src in page.sources):
            tracked += 1
        else:
            missing.append(rel)
    if missing:
        raise SystemExit("Missing shared tracker: " + ", ".join(missing))
    print(f"Tracker coverage: {tracked} content pages; {redirects} redirects (count destination only); {excluded} administrative/header exceptions.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
