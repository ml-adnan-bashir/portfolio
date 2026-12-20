"""Exercise the same discovery function the Pages workflow uses."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.github' / 'ajrak'))
from build import app_titles, catalog, set_app_title


class UploadCatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / 'site'
        self.site.mkdir()
        (self.root / 'Almari').mkdir()

    def upload(self, path, content='<title>New tool</title><main>Test</main>'):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
        return target

    def entries(self):
        return {e['path']: (e['group'], e['course']) for e in catalog(self.site, {}, {})}

    def test_only_site_uploads_and_nested_courses(self):
        expected = {}
        for folder, group, code in [
            ('lecture-apps/cs-260', 'Lecture Apps', 'cs-260'),
            ('lecture-apps/CY752/week 1', 'Lecture Apps', 'cy-752'),
            ('research-apps/lab', 'Research Apps', ''),
            ('apps/custom', 'Apps', ''),
        ]:
            name = folder + '/index.HTM'
            self.upload('site/' + name, '<title>' + folder + '</title>')
            self.upload(folder + '/ignored.html')
            expected[name] = (group, code)
        for ignored in ['projects', 'Almari', 'site/projects', 'site/Almari', 'site/templates']:
            self.upload(ignored + '/index.html')
        self.assertEqual(self.entries(), expected)

    def test_cs260_upload_and_removal(self):
        self.upload('lecture-apps/cs-260/old.html',
                    '<meta http-equiv="refresh" content="0;url=../../site/lecture-apps/cs-260/old.html">')
        self.upload('site/lecture-apps/cs-260/old.html')
        self.upload('site/lecture-apps/cs-260/.drafts/hidden.html')
        self.upload('site/lecture-apps/cs-260/empty.html', '<script src="/site/page-visits.js"></script>')
        self.upload('templates/example.html')
        self.upload('site/analytics.html')
        self.upload('index.html')
        path = self.upload('site/lecture-apps/cs-260/CS260_Practice.html',
                           '<title>CS260 · Computer Networks Tutorial</title>')
        expected = {'lecture-apps/cs-260/old.html': ('Lecture Apps', 'cs-260')}
        self.assertEqual(self.entries(), {**expected,
            'lecture-apps/cs-260/CS260_Practice.html': ('Lecture Apps', 'cs-260')})
        path.unlink()
        self.assertEqual(self.entries(), expected)

    def test_standalone_copies_and_directory_launchers(self):
        self.upload('CS344_Test.html')
        self.upload('lecture-apps/CS260_Lab.htm')
        self.upload('utility.html')
        self.upload('apps/demo.html')
        self.upload('site/apps/demo.html')
        self.upload('site/apps/demo (1).html')
        self.upload('site/lecture-apps/CS260_Lab.htm', '<title>Lecture</title>')
        for app in ('a', 'b'):
            self.upload('site/apps/' + app + '/index.html', '<script src="local.js"></script>')
        self.assertEqual(self.entries(), {
            'lecture-apps/CS260_Lab.htm': ('Lecture Apps', 'cs-260'),
            'apps/demo.html': ('Apps', ''),
            'apps/a/index.html': ('Apps', ''),
            'apps/b/index.html': ('Apps', ''),
        })

    def test_technical_titles_keep_old_urls_and_correct_courses(self):
        routing = 'lecture-apps/cs-260/CS260_Routing_Lab.html'
        robot = 'lecture-apps/cs-344/CS344_Robot_Lab.html'
        for path in [routing, robot]:
            self.upload('site/' + path, '<title>' + path + '</title>')
        apps = {e['path']: e for e in catalog(self.site, {}, {})}
        self.assertEqual(apps[routing]['key'], 'project-routing-algorithms')
        self.assertEqual(apps[routing]['group'], 'Lecture Apps')
        self.assertIn('Bellman–Ford', apps[routing]['topics'])
        self.assertEqual(apps[robot]['course'], 'cs-344')
        titles = app_titles(apps.values())
        self.assertEqual(titles[routing]['title'], 'CS-260 · IP Routing Lab')
        self.assertIn('Robot Steering Simulator', titles[robot]['title'])

    def test_upload_with_generic_title(self):
        self.upload('site/lecture-apps/cs-260/activity99.html',
                    '<title>Activity 99</title><h1>IP <em>Subnetting</em> &amp; CIDR</h1>')
        self.assertEqual(catalog(self.site, {}, {})[0]['title'], 'IP Subnetting & CIDR')

    def test_tab_title_preserves_svg_and_lesson_content(self):
        content = b'<main><svg><title>Diagram</title></svg></main>'
        html = b'<html><title>Lab</title>' + content
        self.assertEqual(set_app_title(html, 'TCP & IP'),
                         b'<html><title>TCP &amp; IP</title>' + content)
