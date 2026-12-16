"""Verify upload order using a temporary history and separate staged files."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.github' / 'ajrak'))
from upload_order import upload_ranks


class UploadOrderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / 'checkout'
        self.repo.mkdir()

    def test_staged_order_replacement_and_automated_tracking(self):
        def git(*args, author='Uploader'):
            subprocess.run(['git', '-c', 'user.name=' + author,
                            '-c', 'user.email=test@example.org', '-c', 'commit.gpgsign=false',
                            *args], cwd=self.repo, check=True)

        git('init', '-q')
        staged = self.root / 'staged'
        (staged / 'site').mkdir(parents=True)
        names = ['site/a.html', 'pdfs/ایک [2].PDF', 'pdfs/first\npart.pdf', 'site/z.html']
        for i, name in enumerate(names):
            file = self.repo / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(name)
            git('add', '--', name)
            if i != 1:
                git('commit', '-qm', 'Upload')
        # These timestamps deliberately contradict repository upload history.
        files = [staged / 'site' / '..' / name for name in names]
        for i, file in enumerate(files):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()
            os.utime(file, (10 - i, 10 - i))
        (self.repo / names[0]).write_text('automated tracking')
        git('commit', '-qam', 'Instrument', author='github-actions[bot]')
        with patch('upload_order.subprocess.check_output', wraps=subprocess.check_output) as log:
            ranks = upload_ranks(staged, iter(files), repo=self.repo)
            self.assertEqual(log.call_count, 1)
        self.assertEqual([ranks[p] for p in files], [1, 2, 2, 3])
        (self.repo / names[0]).write_text('updated by uploader')
        git('commit', '-qam', 'Re-upload')
        with patch('upload_order.CHECKOUT', self.repo):
            ranks = upload_ranks(staged, files)
        self.assertEqual([ranks[p] for p in files], [3, 1, 1, 2])

    def test_local_times_and_empty_collection(self):
        files = [self.root / name for name in ('Z.pdf', 'A.html', 'B.pdf')]
        for file, mtime in zip(files, (30, 15, 15)):
            file.touch()
            os.utime(file, (mtime, mtime))
        ranks = upload_ranks(self.root, files, repo=self.repo)
        self.assertEqual([ranks[p] for p in files], [2, 1, 1])
        self.assertEqual(upload_ranks(self.root, []), {})
