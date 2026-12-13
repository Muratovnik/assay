"""Privacy and reading-order checks for the optional screenshot command."""
import contextlib
import io
import json
import runpy
import subprocess
import stat
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/ui-delivery/scripts/ui_image.py'


def row(text, x=0, y=0):
    return [[word, x + 24 * i, y, 20, 10] for i, word in enumerate(text.split())]


class ImageTests(unittest.TestCase):
    def setUp(self):
        self.module = runpy.run_path(str(SCRIPT))

    def test_wrapped_label(self):
        words = [['местный', 181, 362, 58, 10], ['вариант', 65, 382, 40, 10],
                 ['местныи', 108, 382, 62, 10], ['вариант', 176, 382, 40, 10]]
        self.assertEqual(self.module['candidates'](words),
                         [dict(x=65, y=362, width=174, height=30)])

    def test_separate_controls_and_non_phrases(self):
        label = row('save copy')
        for other in (row('save copy', x=100), row('save copy', y=50),
                      row('save copy', y=18), row('save new', x=48)):
            self.assertEqual(self.module['candidates'](label + other), [])
        for text in ('42 37 42 37', 'save save', 'one two also one two'):
            self.assertEqual(self.module['candidates'](row(text)), [])

    def test_nested_matches_and_sample_limit(self):
        repeated = row('one two one two one two one two')
        self.assertEqual(len(self.module['candidates'](repeated)), 1)
        many = [word for y in range(0, 1500, 50) for word in row('one two one two', y=y)]
        self.assertEqual(len(self.module['candidates'](many)), 20)

    def invoke(self, payload=b'', failure=None):
        out, err = io.StringIO(), io.StringIO()
        main = self.module['main']
        # Clearing the real environment loses empty values for later Windows children.
        with patch.dict(main.__globals__, read_png=lambda path: b'png'), \
                patch('os.environ', {'SystemRoot': 'C:/Windows'}), \
                patch('subprocess.run', side_effect=failure, return_value=subprocess.CompletedProcess([], 0, payload)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = main(['--language', 'ru', 'private.png'])
        return result, out.getvalue(), err.getvalue()

    def test_output_is_only_locations(self):
        words = row('секретный файл. · секретныи файл')
        result, out, err = self.invoke(json.dumps(words, ensure_ascii=False).encode())
        self.assertEqual((result, err), (0, ''))
        self.assertEqual(json.loads(out), dict(count=1, candidates=[dict(x=0, y=0, width=116, height=10)]))

    def test_unusable_ocr_never_passes_or_echoes(self):
        for payload in (b'', b'[]', b'private', b'[["...",1,1,1,1]]', b'[["word","private",1,1,1]]'):
            result, out, err = self.invoke(payload)
            self.assertEqual((result, out), (2, ''))
            self.assertNotIn('private', err)

    def test_timeout_and_decoder_failure(self):
        for error in (RuntimeError('private'), subprocess.TimeoutExpired('private', 20),
                      subprocess.CalledProcessError(2, 'private', stderr=b'private')):
            result, out, err = self.invoke(failure=error)
            self.assertEqual((result, out), (2, ''))
            self.assertNotIn('private', err)

    def test_no_candidates_is_valid(self):
        result, out, err = self.invoke(json.dumps(row('one two')).encode())
        self.assertEqual((result, err), (0, ''))
        self.assertEqual(json.loads(out), dict(count=0, candidates=[]))

    @unittest.skipUnless(sys.platform == 'win32', 'Windows file attributes')
    def test_refuse_nonlocal_or_unsafe_paths_before_open(self):
        read = self.module['read_png']
        with patch.object(Path, 'open') as opened, patch.object(Path, 'lstat') as inspect:
            for path in (r'\\host\share\private.png', r'\\?\C:\private.png',
                         r'\\.\pipe\private.png', 'NUL.png', 'a:stream.png', 'a.png:bad.png'):
                with self.assertRaises(ValueError):
                    read(path)
            inspect.assert_not_called()
            regular = SimpleNamespace(st_file_attributes=0, st_mode=stat.S_IFREG, st_nlink=1, st_size=2**30)
            link = SimpleNamespace(st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            for info in (link, regular):
                inspect.return_value = info
                with self.assertRaises(ValueError):
                    read('private.png')
            opened.assert_not_called()

    def test_unsupported_system(self):
        read = self.module['read_png']
        with patch.object(sys, 'platform', 'linux'):
            with self.assertRaises(OSError):
                read('private.png')


class CommandTests(unittest.TestCase):
    def test_cli_rejects_bad_arguments_without_echo(self):
        for args in (['private.png'], ['--language', 'private!', 'file.png'],
                     ['--language', 'ru', 'private.png', 'file.png']):
            run = subprocess.run([sys.executable, '-B', str(SCRIPT), *args], capture_output=True)
            self.assertEqual((run.returncode, run.stdout), (2, b''))
            self.assertEqual(run.stderr.strip(), b'ui-image: invalid arguments')
