"""Public Almari discovery, compatibility redirects and release validation."""
import json
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

LEGACY_ROUTES = json.loads(Path(__file__).with_name("legacy-routes.json").read_text(encoding="utf-8"))
ROOT_PAGES = ("index.html", "about.html", "apps.html", "projects.html",
              "research.html", "teaching.html", "lecture-apps.html", "research-apps.html")


def almari_paths(root):
    """Discover public HTML recursively; the collection's own index is reserved."""
    folder = root / "Almari"
    if not folder.is_dir():
        raise ValueError("Missing Almari directory")
    return sorted(path for path in folder.rglob("*")
                  if path.is_file() and not path.is_symlink()
                  and path.suffix.lower() in {".html", ".htm"}
                  and path != folder / "index.html"
                  and not any(part.startswith(".") for part in path.relative_to(folder).parts))


def redirect_html(destination):
    """Preserve query and fragment on old resource URLs."""
    encoded = json.dumps(destination, ensure_ascii=True).replace("<", "\\u003c")
    href = escape(destination, quote=True)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<title>Opening resource</title><script>location.replace(' + encoded +
            '+location.search+location.hash)</script><noscript><meta http-equiv="refresh" '
            'content="0;url=' + href + '"></noscript></head><body><a href="' +
            href + '">Open resource</a></body></html>\n')


def write_legacy_redirects(root):
    """Generate old root URLs only in the deployment staging tree."""
    for name, destination in LEGACY_ROUTES.items():
        if not (root / destination).is_file():
            raise ValueError(f"Legacy URL {name} has a missing target: {destination}")
        output = root / name
        expected = redirect_html(destination)
        if output.exists() and output.read_text(encoding="utf-8") != expected:
            raise ValueError(f"Reserved legacy filename conflicts with an upload: {name}")
        output.write_text(expected, encoding="utf-8")


class Catalog(HTMLParser):
    def __init__(self):
        super().__init__()
        self.section = None
        self.in_nav = False
        self.nav = set()
        self.home = set()
        self.almari = []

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
            if self.section == "apps" and "tile" in data.get("class", "").split() and href.startswith("../Almari/"):
                self.almari.append(href)

    def handle_endtag(self, tag):
        if tag == "section":
            self.section = None
        elif tag == "nav":
            self.in_nav = False


def validate_release(root):
    """Fail the publish job if a required page, old URL or Almari tile is missing."""
    for path in (*ROOT_PAGES, "Almari/index.html", "site/index.html", "site/almari.html",
                 "site/portfolio-header.html", "site/page-visits.js"):
        if not (root / path).is_file():
            raise ValueError(f"Missing published file: {path}")
    for name, destination in LEGACY_ROUTES.items():
        if not (root / destination).is_file() or (root / name).read_text(encoding="utf-8") != redirect_html(destination):
            raise ValueError(f"Broken legacy route: {name}")
    parser = Catalog()
    parser.feed((root / "site/index.html").read_text(encoding="utf-8"))
    expected = {quote("../" + p.relative_to(root).as_posix()) for p in almari_paths(root)}
    if set(parser.almari) != expected or len(parser.almari) != len(expected):
        raise ValueError(f"Almari catalog mismatch: missing={expected - set(parser.almari)}, extra={set(parser.almari) - expected}")
    if "#apps" not in parser.nav or "#apps" not in parser.home or "#almari" in parser.nav:
        raise ValueError("Apps Almari must appear as one collection in navigation and Home")
    print(f"Release validation passed: {len(expected)} Almari entries and {len(LEGACY_ROUTES)} legacy URLs.")
