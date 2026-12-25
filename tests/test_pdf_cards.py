"""Formatting and safe rendering for PDF uploads and the public bylines."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.github' / 'ajrak'))
from build import AppCredits
from pdf_cards import describe, display_name, pdf_card


class PdfCardTests(unittest.TestCase):
    def test_display_names(self):
        for path, title in [
            ('01_cs260_networks_and_ai.pdf', 'CS260 Networks and AI'),
            ('the_cloud_covenant_by_adnan_bashir.pdf', 'The Cloud Covenant by ADNAN BASHIR'),
            ('bashir-benchmark_nat_ics_mcqs.pdf', 'Bashir Benchmark NAT-ICS MCQs'),
            ('CyberCraft_and_IoT.PDF', 'CyberCraft and IoT')
        ]:
            self.assertEqual(display_name(Path(path)), title)

    @patch('pdf_cards.pdf_metadata', return_value={})
    def test_future_upload(self, metadata):
        name = 'new_sort_diagram_2027.PdF'
        url = '../research/plots/' + name
        details = describe(Path(name), url)
        self.assertEqual(details['title'], 'New SORT Diagram')
        self.assertEqual(details['year'], '2027')
        html = pdf_card(details, url, 'previews/one.webp')
        self.assertIn('<strong>New SORT Diagram</strong>', html)
        self.assertIn('<img src="previews/one.webp"', html)
        self.assertEqual(html.count(f'href="{url}"'), 2)

    @patch('pdf_cards.pdf_metadata', return_value={'Title':'Security & <Trust>', 'Author':'Adnan Bashir'})
    def test_metadata_and_escaping(self, metadata):
        name = 'Lecture 4.pdf'
        details = describe(Path(name), '../handouts/' + name)
        self.assertEqual(details['credit'], 'ADNAN BASHIR')
        html = pdf_card(details, name, None, category='books', folder='Books')
        self.assertIn('<strong>Security &amp; &lt;Trust&gt;</strong>', html)
        self.assertNotIn('<Trust>', html)
        self.assertIn('href="Lecture%204.pdf"', html)
        self.assertIn('pdf-fallback', html)

    @patch('pdf_cards.pdf_metadata', return_value={'Title':'Microsoft Word - drafts.docx'})
    def test_brand_and_authorship(self, metadata):
        for path, credit, title in [
            ('notes/bashir_benchmark_practice.pdf', 'Bashir Benchmark', 'Practice'),
            ('books/bashir-benchmark/guide.pdf', 'Bashir Benchmark', 'Guide'),
            ('showcase/notes_by_adnan_bashir.pdf', 'ADNAN BASHIR', 'Notes'),
            ('practice-papers/cs344_mock.pdf', '', 'CS344 Mock'),
            ('strategies/nat-ics_guide.pdf', 'Bashir Benchmark', 'NAT-ICS Guide')
        ]:
            details = describe(Path(path), '../handouts/' + path)
            self.assertEqual((details['credit'], details['title']), (credit, title))

    def test_rendered_credits_leave_scripts_and_paths_intact(self):
        html = (b'<title>Adnan Bashir</title>\n<a href="Adnan Bashir.pdf">adnan bashir</a>'
                b'<script>const author = "Adnan Bashir";</script><p>bashir benchmark</p>')
        result = AppCredits().format_html(html)
        self.assertIn(b'<title>ADNAN BASHIR</title>', result)
        self.assertIn(b'<a href="Adnan Bashir.pdf">ADNAN BASHIR</a>', result)
        self.assertIn(b'const author = "Adnan Bashir";', result)
        self.assertIn(b'<p>Bashir Benchmark</p>', result)

    def test_footer_preserves_name_case(self):
        html = b'<div id="portfolio-credit">Designed with <span>heart</span> by ADNAN BASHIR</div><p>Adnan Bashir</p>'
        result = AppCredits().format_html(html)
        self.assertIn(b'by Adnan Bashir</div><p>ADNAN BASHIR</p>', result)
