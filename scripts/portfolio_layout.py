"""Build-only compatibility links and validation for the one site/ source tree."""
import json
import posixpath
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

LEGACY_ROUTES = json.loads(Path(__file__).with_name("legacy-routes.json").read_text(encoding="utf-8"))

# Keep the owner's unlisted app available to existing direct links.
def catalog_hidden(path):
    return path.casefold() == "site/apps/cloudlens.html"


def redirect_html(destination):
    """Preserve query and fragment on old resource URLs."""
    encoded = json.dumps(destination, ensure_ascii=True).replace("<", "\\u003c")
    href = escape(destination, quote=True)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<title>Opening resource</title><script>location.replace(' + encoded +
            '+location.search+location.hash)</script><noscript><meta http-equiv="refresh" '
            'content="0;url=' + href + '"></noscript></head><body><a href="' +
            href + '">Open resource</a></body></html>\n')


def legacy_links(root):
    """Every historical route points straight to its current file under site/."""
    root = root.resolve()
    for name, destination in LEGACY_ROUTES.items():
        output, target = root / name, root / destination
        if (not output.resolve().is_relative_to(root) or output.is_symlink()
                or not target.resolve().is_relative_to(root / "site") or not target.is_file()
                or destination in LEGACY_ROUTES):
            raise ValueError(f"Invalid or missing legacy route: {name} -> {destination}")
        relative = posixpath.relpath(destination, posixpath.dirname(name) or ".")
        yield output, redirect_html(quote(relative))


def write_legacy_redirects(root):
    """Create compatibility pages in the staging tree only, never in the checkout."""
    for output, expected in legacy_links(root):
        if output.exists() and output.read_text(encoding="utf-8") != expected:
            raise ValueError(f"Reserved legacy filename conflicts with an upload: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(expected, encoding="utf-8")


class Catalog(HTMLParser):
    def __init__(self):
        super().__init__()
        self.section = None
        self.in_nav = False
        self.nav = set()
        self.home = set()
        self.collection_links = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "section":
            self.section = data.get("id")
        elif tag == "nav":
            self.in_nav = True
        elif tag == "a" and "href" in data:
            href = data["href"]
            if self.in_nav:
                self.nav.add(href)
            if self.section == "home":
                self.home.add(href)
            if (self.section in {"apps", "misc-apps", "lecture-apps", "research-apps"}
                    and not href.startswith("#") and "tile" in data.get("class", "").split()):
                self.collection_links.append(unquote(href))

    def handle_endtag(self, tag):
        if tag == "section":
            self.section = None
        elif tag == "nav":
            self.in_nav = False


def validate_release(root, expected):
    """Confirm catalog completeness, canonical links and valid historical URLs."""
    for path in ("index.html", "site/index.html", "site/portfolio-header.html", "site/page-visits.js"):
        if not (root / path).is_file():
            raise ValueError(f"Missing published file: {path}")
    for output, expected_html in legacy_links(root):
        if not output.is_file() or output.read_text(encoding="utf-8") != expected_html:
            raise ValueError(f"Broken legacy route: {output}")
    parser = Catalog()
    site = (root / "site").resolve()
    parser.feed((site / "index.html").read_text(encoding="utf-8"))
    for href in parser.collection_links:
        path = (site / href).resolve()
        if not path.is_relative_to(site) or not path.is_file():
            raise ValueError(f"Invalid catalog URL: {href}")
        rel = "site/" + path.relative_to(site).as_posix()
        if catalog_hidden(rel) or rel in LEGACY_ROUTES:
            raise ValueError(f"Hidden app or alias listed: {href}")
    if sorted(parser.collection_links) != sorted(set(expected)):
        raise ValueError("The App Store must list every visible app exactly once")
    if "#apps" not in parser.nav or "#apps" not in parser.home or "#almari" in parser.nav:
        raise ValueError("The App Store must appear as one collection in navigation and Home")
    print(f"Release validation passed: {len(parser.collection_links)} apps and {len(LEGACY_ROUTES)} legacy URLs.")
