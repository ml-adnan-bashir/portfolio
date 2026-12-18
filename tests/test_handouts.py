"""Exercise handout discovery and the HTML used on both Home and Study Shelf."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.github' / 'ajrak'))
from handouts import CATEGORIES, pdf_uploads, shelf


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
        file = self.upload('site/handouts/CS260/Week 1/Notes.PDF')
        self.upload('site/handouts/README.md')
        self.upload('handouts/ignored.pdf')
        self.upload('site/handouts/.old/Notes.pdf')
        self.upload('site/handouts/.hidden.pdf')
        self.upload('site/handouts/Guide.pdf')
        self.upload('elsewhere/Test.pdf')
        (self.root / 'site/handouts/link.pdf').symlink_to(file)
        self.assertEqual([(url, group) for _, url, group in pdf_uploads(self.site)],
                         [('handouts/CS260/Week 1/Notes.PDF', 'CS260 / Week 1'),
                          ('handouts/Guide.pdf', '')])
        file.unlink()
        self.assertEqual(len(list(pdf_uploads(self.site))), 1)

    @patch('handouts.make_snippet', return_value=None)
    def test_safe_links_and_fallback(self, render):
        self.upload('site/handouts/CS344_AI & <B> #1.PdF')
        self.upload('site/handouts/CS260_Cheat_Sheet.pdf', b'second')
        cards, count, home = shelf(self.site, [])
        self.assertEqual(count, 2)
        self.assertEqual(home, '')
        self.assertIn('CS344 AI &amp; &lt;B&gt; #1', cards)
        self.assertLess(cards.index('CS260 Cheat Sheet'), cards.index('CS344 AI'))
        self.assertIn('handouts/CS344_AI%20%26%20%3CB%3E%20%231.PdF', cards)
        self.assertEqual(cards.count(' download '), 2)
        self.assertNotIn('<img', cards)

    @patch('handouts.make_snippet', return_value=2)
    def test_categories_and_nested_labels(self, render):
        for key in CATEGORIES:
            self.upload(f'site/handouts/{key}/CS260/{key}.pdf', key.encode())
        self.upload('site/handouts/Field & Lab/Guide.PDF', b'guide')
        cards, count, home = shelf(self.site, [])
        self.assertEqual(count, len(CATEGORIES) + 1)
        for key, label in CATEGORIES.items():
            self.assertIn(f'data-category="{key}"', cards)
            self.assertIn(label.replace('&', '&amp;') + ' / CS260', cards)
        self.assertIn('Miscellaneous / Field &amp; Lab', cards)
        self.assertIn('Showcase / CS260', home)
        self.assertEqual(home.count('class="shelf-card"'), 1)
        self.assertIn(home, cards)

    @patch('handouts.make_snippet', return_value=1)
    def test_showcase_wins_over_duplicate_pdf_and_legacy_url(self, render):
        self.upload('site/handouts/cheat-sheets/Copy.pdf')
        featured = self.upload('site/handouts/showcase/Toolkit.pdf')
        legacy = self.upload('site/pdfs/Old.pdf')
        other = self.upload('site/pdfs/Other.pdf', b'other')
        cards, count, home = shelf(self.site, [('Old', legacy, 'pdfs/Old.pdf'),
                                              ('Other', other, 'pdfs/Other.pdf')])
        self.assertEqual(count, 2)
        self.assertEqual(render.call_count, 2)
        self.assertIn('handouts/showcase/Toolkit.pdf', home)
        self.assertIn('pdfs/Other.pdf', cards)
        self.assertNotIn('pdfs/Old.pdf', cards)
        self.assertNotIn('Copy.pdf', cards)
        featured.unlink()
        cards, count, home = shelf(self.site, [])
        self.assertEqual((count, home), (1, ''))
        self.assertIn('Copy.pdf', cards)

    @patch('handouts.make_snippet', return_value=1)
    def test_showcase_uses_commit_order_from_checkout(self, render):
        # Stage files separately like GitHub Pages. The older PDF has a later mtime.
        checkout = self.root / 'checkout'
        checkout.mkdir()

        def git(*args):
            subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                            '-c', 'commit.gpgsign=false', *args], cwd=checkout, check=True)

        git('init', '-q')
        first = 'site/handouts/showcase/A.pdf'
        last = 'site/handouts/showcase/Z [2].PDF'
        for name in (first, last):
            self.upload('checkout/' + name, name.encode())
            git('add', '--', name)
            git('commit', '-qm', 'Upload')
            self.upload(name, name.encode())
        os.utime(self.root / last, (1, 1))
        with patch('handouts.CHECKOUT', checkout):
            cards, count, home = shelf(self.site, [])
            self.assertEqual(count, 2)
            self.assertIn('Z%20%5B2%5D.PDF', home)
            self.assertIn(home, cards)
            self.upload('checkout/' + first, b'revised')
            git('commit', '-qam', 'Replace PDF')
            self.upload(first, b'revised')
            self.assertIn('A.pdf', shelf(self.site, [])[2])
            (self.root / first).unlink()
            self.assertIn('Z%20%5B2%5D.PDF', shelf(self.site, [])[2])

    @patch('handouts.make_snippet', return_value=1)
    def test_showcase_local_timestamp_fallback(self, render):
        older = self.upload('site/handouts/showcase/Old.pdf')
        self.upload('site/handouts/showcase/New.pdf', b'new')
        os.utime(older, (1, 1))
        with patch('handouts.CHECKOUT', self.root):
            self.assertIn('New.pdf', shelf(self.site, [])[2])

    def test_preview_changes_with_pdf_bytes(self):
        def render(pdf, preview):
            preview.parent.mkdir(parents=True, exist_ok=True)
            preview.write_bytes(b'preview')
            return 1

        file = self.upload('site/handouts/Notes.pdf')
        with patch('handouts.make_snippet', render):
            html, _, _ = shelf(self.site, [])
            file.write_bytes(b'revision')
            revised, _, _ = shelf(self.site, [])
            self.assertEqual(len(list((self.site / 'previews/handouts').glob('*.webp'))), 1)
            file.unlink()
            self.assertEqual(shelf(self.site, []), ('', 0, ''))
            self.assertFalse(list((self.site / 'previews/handouts').glob('*.webp')))
        self.assertIn('PDF · 1 page · ', html)
        self.assertNotEqual(re.search(r'<img src="([^"]+)"', html)[1],
                            re.search(r'<img src="([^"]+)"', revised)[1])
