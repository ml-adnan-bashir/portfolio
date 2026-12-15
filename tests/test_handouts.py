"""Exercise handout discovery and the HTML used on both Home and Study Shelf."""
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.github' / 'ajrak'))
from handouts import pdf_uploads, shelf


class StudyShelfTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / 'site'
        self.site.mkdir()

    def upload(self, name, content=b'example'):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_nested_files_and_removal(self):
        file = self.upload('handouts/CS260/Week 1/Notes.PDF')
        self.upload('handouts/README.md')
        self.upload('handouts/.old/Notes.pdf')
        self.upload('handouts/.hidden.pdf')
        self.upload('site/handouts/Guide.pdf')
        self.upload('elsewhere/Test.pdf')
        (self.root / 'handouts/link.pdf').symlink_to(file)
        self.assertEqual([(url, group) for _, url, group in pdf_uploads(self.site)],
                         [('../handouts/CS260/Week 1/Notes.PDF', 'CS260 / Week 1'),
                          ('handouts/Guide.pdf', '')])
        file.unlink()
        self.assertEqual(len(list(pdf_uploads(self.site))), 1)

    @patch('handouts.make_snippet', return_value=None)
    def test_safe_links_and_fallback(self, render):
        self.upload('handouts/CS344_AI & <B> #1.PdF')
        self.upload('handouts/CS260_Cheat_Sheet.pdf')
        cards, count = shelf(self.site, [])
        self.assertEqual(count, 2)
        self.assertIn('CS344 AI &amp; &lt;B&gt; #1', cards)
        self.assertLess(cards.index('CS260 Cheat Sheet'), cards.index('CS344 AI'))
        self.assertIn('../handouts/CS344_AI%20%26%20%3CB%3E%20%231.PdF', cards)
        self.assertEqual(cards.count(' download '), 2)
        self.assertNotIn('<img', cards)

    def test_preview_changes_with_pdf_bytes(self):
        def render(pdf, preview):
            preview.parent.mkdir(parents=True, exist_ok=True)
            preview.write_bytes(b'preview')
            return 1

        file = self.upload('handouts/Notes.pdf')
        with patch('handouts.make_snippet', render):
            html, _ = shelf(self.site, [])
            file.write_bytes(b'revision')
            revised, _ = shelf(self.site, [])
            self.assertEqual(len(list((self.site / 'previews/handouts').glob('*.webp'))), 1)
            file.unlink()
            self.assertEqual(shelf(self.site, []), ('', 0))
            self.assertFalse(list((self.site / 'previews/handouts').glob('*.webp')))
        self.assertIn('PDF · 1 page · ', html)
        self.assertNotEqual(re.search(r'<img src="([^"]+)"', html)[1],
                            re.search(r'<img src="([^"]+)"', revised)[1])
