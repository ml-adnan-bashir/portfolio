"""Exercise canonical upload locations and build-only compatibility links."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import portfolio_layout as layout


class LayoutTests(unittest.TestCase):
    def test_only_one_source_tree(self):
        for name in ("apps", "projects", "Almari", "lecture-apps", "research-apps", "templates",
                     "handouts", "research", "site/archive", "site/projects"):
            self.assertFalse((ROOT / name).exists(), name)
        for name in layout.LEGACY_ROUTES:
            self.assertFalse((ROOT / name).exists(), name)
        for folder in ("apps", "lecture-apps", "research-apps", "handouts", "research"):
            self.assertTrue((ROOT / "site" / folder).is_dir(), folder)
        aliases = json.loads((ROOT / ".github/ajrak/pdf-aliases.json").read_text())
        for source, target in aliases.items():
            self.assertFalse((ROOT / source).exists(), source)
            self.assertTrue(target.startswith("site/"), target)

    def test_nested_legacy_redirects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "site/apps/new name.html"
            target.parent.mkdir(parents=True)
            target.write_text("demo")
            routes = {old: "site/apps/new name.html" for old in ("old.html", "apps/demo/index.html")}
            with patch.dict(layout.LEGACY_ROUTES, routes, clear=True):
                layout.write_legacy_redirects(root)
                for old, prefix in (("old.html", ""), ("apps/demo/index.html", "../../")):
                    redirect = (root / old).read_text()
                    self.assertIn(f'location.replace("{prefix}site/apps/new%20name.html"+location.search+location.hash)', redirect)
                layout.write_legacy_redirects(root)
                (root / "old.html").write_text("do not overwrite")
                with self.assertRaises(ValueError):
                    layout.write_legacy_redirects(root)
                target.unlink()
                with self.assertRaises(ValueError):
                    layout.write_legacy_redirects(root)

    def test_outside_site_target_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "site").mkdir()
            (root / "outside.html").write_text("unpublished")
            with patch.dict(layout.LEGACY_ROUTES, {"old.html": "site/../outside.html"}, clear=True):
                with self.assertRaises(ValueError):
                    layout.write_legacy_redirects(root)

    def test_release_requires_one_tile_per_visible_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("index.html", "site/apps/demo.html", "site/portfolio-header.html", "site/page-visits.js"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("")
            home = '<nav><a href="#apps">Apps</a></nav><section id="home"><a href="#apps">Apps</a></section>'
            site = root / "site/index.html"
            with patch.dict(layout.LEGACY_ROUTES, {}, clear=True):
                for count in (1, 0, 2):
                    tile = '<a class="tile" href="apps/demo.html">New</a>'
                    site.write_text(home + '<section id="misc-apps">' + tile * count + '</section>')
                    if count == 1:
                        layout.validate_release(root, ["apps/demo.html"])
                    else:
                        with self.assertRaises(ValueError):
                            layout.validate_release(root, ["apps/demo.html"])
        self.assertTrue(layout.catalog_hidden("site/apps/CloudLens.html"))


if __name__ == "__main__":
    unittest.main()
