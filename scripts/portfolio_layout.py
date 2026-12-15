"""Public Almari discovery, compatibility redirects and release validation."""
import json
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit
import re

LEGACY_ROUTES = json.loads(Path(__file__).with_name("legacy-routes.json").read_text(encoding="utf-8"))
ROOT_PAGES = ("index.html", "about.html", "apps.html", "projects.html",
              "research.html", "teaching.html", "lecture-apps.html", "research-apps.html")

# Explicit owner preference: keep historical CloudLens URLs working, but do not list the app.
HIDDEN_CATALOG_PATHS = frozenset({
    "site/apps/cloudlens.html", "almari/cloudlens.html",
    "apps/cloudlens.html", "cloudlens.html",
})

def catalog_hidden(path):
    return path.casefold() in HIDDEN_CATALOG_PATHS

class RedirectTarget(HTMLParser):
    def __init__(self):
        super().__init__()
        self.destination = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "meta" and (data.get("http-equiv") or "").lower() == "refresh":
            match = re.fullmatch(r"\s*0(?:\.0*)?\s*;\s*url\s*=\s*(.+?)\s*", data.get("content") or "", re.I)
            if match:
                self.destination = match[1].strip("\"'")

def local_redirect_target(root, path):
    """Follow immediate, local HTML aliases only; never conflate distinct query/hash views."""
    root = root.resolve()
    current = path.resolve()
    seen = set()
    origin = "https://ml-adnan-bashir.github.io"
    for _ in range(12):
        if not current.is_relative_to(root) or current in seen or not current.is_file():
            return None
        seen.add(current)
        with current.open(encoding="utf-8-sig", errors="replace") as f:
            head = f.read(65536)
        parser = RedirectTarget()
        parser.feed(head)
        if not parser.destination:
            return current.relative_to(root).as_posix() if len(seen) > 1 else None
        url = urlsplit(urljoin(origin + "/portfolio/" + quote(current.relative_to(root).as_posix()), parser.destination))
        if url.scheme != "https" or url.netloc != "ml-adnan-bashir.github.io" or not url.path.startswith("/portfolio/") or url.query or url.fragment:
            return None
        current = (root / unquote(url.path.removeprefix("/portfolio/"))).resolve()
        if current.is_dir():
            current = current / "index.html"
        if current.suffix.lower() not in (".html", ".htm"):
            return None
    return None

def visible_almari_paths(root, canonical_paths):
    """List standalone uploads and unique aliases; suppress aliases to already-listed apps."""
    covered = set(canonical_paths)
    visible = []
    for path in almari_paths(root):
        rel = path.relative_to(root).as_posix()
        target = local_redirect_target(root, path)
        if catalog_hidden(rel) or (target and (catalog_hidden(target) or target in covered)):
            continue
        visible.append(path)
        covered.add(target or rel)
    return visible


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
            if self.section in {"apps", "misc-apps", "lecture-apps", "research-apps"} and not href.startswith("#") and "tile" in data.get("class", "").split():
                self.collection_links.append(href)
                if self.section in {"apps", "misc-apps"} and href.startswith("../Almari/"):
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
    canonical_paths = set()
    for href in parser.collection_links:
        path = (root / "site" / unquote(href)).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError(f"Invalid catalog URL: {href}")
        rel = path.relative_to(root.resolve()).as_posix()
        if catalog_hidden(rel) or (catalog_hidden(local_redirect_target(root, path) or '')):
            raise ValueError(f"Hidden application listed: {href}")
        if not href.startswith("../Almari/"):
            canonical_paths.add(rel)
    expected = {quote("../" + p.relative_to(root).as_posix()) for p in visible_almari_paths(root, canonical_paths)}
    if "<small>Almari</small>" in (root / "site/index.html").read_text(encoding="utf-8"):
        raise ValueError("Folder-origin labels must not appear on app tiles")
    if set(parser.almari) != expected or len(parser.almari) != len(expected):
        raise ValueError(f"Almari catalog mismatch: missing={expected - set(parser.almari)}, extra={set(parser.almari) - expected}")
    if "#apps" not in parser.nav or "#apps" not in parser.home or "#almari" in parser.nav:
        raise ValueError("Apps Almari must appear as one collection in navigation and Home")
    print(f"Release validation passed: {len(expected)} Almari entries and {len(LEGACY_ROUTES)} legacy URLs.")
