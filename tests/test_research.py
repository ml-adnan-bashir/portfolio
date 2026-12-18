"""The research gallery lists only research uploads and selected published papers."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.github' / 'ajrak'))
from research import research_papers


class ResearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / 'site'
        self.site.mkdir()

    def upload(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    @patch('research.make_cover', return_value=False)
    def test_collections_and_fallback(self, cover):
        pdf = self.upload('site/pdfs/paper.pdf', b'published')
        self.upload('site/previews/paper.webp', b'image')
        self.upload('site/research/copy.pdf', b'published')
        self.upload('site/research/plots/A & B #1.PDF', b'diagram')
        self.upload('site/research/Model.pdf', b'model')
        self.upload('site/handouts/Notes.pdf', b'notes')
        self.upload('site/research/.drafts/Test.pdf', b'draft')
        self.upload('site/research/README.md', b'readme')
        self.upload('research/ignored.pdf', b'outside')
        html = research_papers(self.site, [('Paper', pdf, 'pdfs/paper.pdf', 'previews/paper.webp')])
        self.assertEqual(html.count('class="paper-open"'), 3)
        self.assertEqual(html.count(' download '), 3)
        self.assertIn('previews/paper.webp', html)
        self.assertIn('pdfs/paper.pdf', html)
        self.assertIn('research/Model.pdf', html)
        self.assertIn('research/plots/A%20%26%20B%20%231.PDF', html)
        self.assertIn('A &amp; B #1', html)
        self.assertEqual(cover.call_count, 2)

    @patch('research.make_cover', return_value=False)
    @patch('pdf_cards.pdf_metadata', return_value={})
    def test_publication_year_ties_and_undated_papers(self, metadata, cover):
        for name in ['Beta_2021', 'Zeta_2024', 'Alpha_2021', 'Undated', '2008_Early']:
            self.upload('site/research/' + name + '.pdf', name.encode())
        html = research_papers(self.site, [])
        titles = ['Zeta', 'Alpha', 'Beta', 'Early', 'Undated']
        positions = [html.index(f'<strong>{title}</strong>') for title in titles]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(html.count('data-publication-year="2021"'), 2)
        self.assertNotIn('data-upload-rank', html)

    def test_replaced_and_removed_uploads(self):
        def render(pdf, preview):
            preview.write_bytes(b'image')
            return True

        pdf = self.upload('site/research/diagram.pdf', b'one')
        shelf = self.upload('site/previews/handouts/12345678901234567890.webp', b'shelf')
        with patch('research.make_cover', side_effect=render):
            old = research_papers(self.site, [])
            pdf.write_bytes(b'two')
            new = research_papers(self.site, [])
            self.assertNotEqual(old, new)
            self.assertEqual(len(list(shelf.parent.glob('research-*.webp'))), 1)
            pdf.unlink()
            self.assertEqual(research_papers(self.site, []), '')
            self.assertEqual(list(shelf.parent.iterdir()), [shelf])
