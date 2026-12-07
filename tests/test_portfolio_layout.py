"""Stdlib tests for the public collection and old URL compatibility."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import portfolio_layout as layout


class LayoutTests(unittest.TestCase):
    def test_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ["Almari/index.html", "Almari/new tool.HTML", "Almari/nested/index.htm",
                         "Almari/.hidden/private.html", "Almari/notes.txt", "elsewhere/page.html"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("test")
            self.assertEqual([p.relative_to(root).as_posix() for p in layout.almari_paths(root)],
                             ["Almari/nested/index.htm", "Almari/new tool.HTML"])

    def test_legacy_redirect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "site/apps/demo.html"
            target.parent.mkdir(parents=True)
            target.write_text("demo")
            with patch.dict(layout.LEGACY_ROUTES, {"old.html": "site/apps/demo.html"}, clear=True):
                layout.write_legacy_redirects(root)
                redirect = (root / "old.html").read_text()
                self.assertIn('location.replace("site/apps/demo.html"+location.search+location.hash)', redirect)
                layout.write_legacy_redirects(root)
                (root / "old.html").write_text("do not overwrite")
                with self.assertRaises(ValueError):
                    layout.write_legacy_redirects(root)
                target.unlink()
                with self.assertRaises(ValueError):
                    layout.write_legacy_redirects(root)

    def test_release_detects_missing_tile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in (*layout.ROOT_PAGES, "Almari/index.html", "Almari/new tool.html",
                         "site/index.html", "site/almari.html", "site/portfolio-header.html", "site/page-visits.js"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("")
            home = '<nav><a href="#apps">Almari</a></nav><section id="home"><a href="#apps">Almari</a></section>'
            site = root / "site/index.html"
            with patch.dict(layout.LEGACY_ROUTES, {}, clear=True):
                site.write_text(home + '<section id="apps"><a class="tile" href="../Almari/new%20tool.html">New</a></section>')
                layout.validate_release(root)
                site.write_text(home + '<section id="apps"></section>')
                with self.assertRaises(ValueError):
                    layout.validate_release(root)

    def test_skip_duplicate_aliases_and_cloudlens(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ["Almari/index.html", "site/apps/example.html", "site/apps/CloudLens.html",
                         "Almari/unique.html", "Almari/independent.html"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("<title>Example</title><body>Content</body>")
            for name, target in [("alias.html", "../site/apps/example.html"),
                                 ("CloudLens.html", "../site/apps/CloudLens.html"),
                                 ("external.html", "https://example.com/app"),
                                 ("query.html", "../site/apps/example.html?mode=other")]:
                (root / "Almari" / name).write_text(layout.redirect_html(target))
            visible = layout.visible_almari_paths(root, {"site/apps/example.html"})
            self.assertEqual([p.name for p in visible], ["external.html", "independent.html", "query.html", "unique.html"])
            self.assertTrue(layout.catalog_hidden("site/apps/CloudLens.html"))
            self.assertEqual(layout.local_redirect_target(root, root/"Almari/alias.html"), "site/apps/example.html")
            self.assertIsNone(layout.local_redirect_target(root, root/"Almari/query.html"))


if __name__ == "__main__":
    unittest.main()
