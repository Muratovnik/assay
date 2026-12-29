import hashlib
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

SOURCE = Path(__file__).resolve().parents[1] / "skill-sources" / "slop_sans.py"
spec = spec_from_file_location("slop_sans", SOURCE)
checker = module_from_spec(spec)
spec.loader.exec_module(checker)


class SlopSansTest(unittest.TestCase):
    def setUp(self):
        self.hb = Mock(__version__="0.57.0", HarfBuzzError=RuntimeError)
        self.hb.Buffer.side_effect = Mock
        self.hb.shape.side_effect = self.shape
        self.enterContext(patch.dict(sys.modules, uharfbuzz=self.hb))
        self.https = self.enterContext(patch.object(checker, "HTTPSConnection"))
        self.delta = 1291
        self.samples = []

    def shape(self, font, buffer, features):
        self.assertEqual(font.scale, (2048, 2048))
        text = "".join(map(chr, buffer.add_codepoints.call_args.args[0]))
        if "kern" in features:
            self.assertEqual((features["calt"], features["kern"]), (0, 0))
            delta = 0
            if features["ss03"]:
                self.samples.append(text)
                delta = self.delta
            buffer.glyph_positions = [SimpleNamespace(x_advance=300),
                                      SimpleNamespace(x_advance=400 + delta)]
        else:
            self.assertEqual(features["ss03"], 0)
            buffer.glyph_infos = [
                SimpleNamespace(cluster=i, codepoint=ord(c) + (features["calt"] and c.isupper()))
                for i, c in enumerate(text)
            ]

    def run_check(self, text, expected, *args):
        output = io.StringIO()
        raw = text.encode() if isinstance(text, str) else text
        with patch.object(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(raw))), \
                redirect_stdout(output):
            status = checker.main(["-", *args])
        self.assertEqual(status, expected, output.getvalue())
        return json.loads(output.getvalue())

    def local(self, text, expected):
        with patch.object(checker, "FONT_SHA256", hashlib.sha256(SOURCE.read_bytes()).hexdigest()):
            report = self.run_check(text, expected, "--font", str(SOURCE))
        self.https.assert_not_called()
        return report

    def test_phrase_columns_and_original_lines(self):
        result = self.local("😀 ON IT here NOW\r\n\nYES", 1)
        self.assertEqual(result["phrases"], [
            {"line": 1, "start": 3, "end": 7, "phrase": "ON IT"},
            {"line": 1, "start": 14, "end": 16, "phrase": "NOW"},
            {"line": 3, "start": 1, "end": 3, "phrase": "YES"},
        ])
        self.assertEqual(result["editor"]["reason"], "too_few_words")
        self.assertNotIn("here", json.dumps(result))

    def test_normalization_and_thresholds(self):
        self.assertEqual(self.local("word " * 44, 0)["editor"]["reason"], "too_few_words")
        report = self.local("word " * 39 + "☆ " * 6, 0)
        self.assertEqual(report["editor"]["reason"], "too_few_normalized_words")
        self.assertFalse(self.samples)
        text = "it’s\t123/ok—fine! " + "word " * 36 + "☆ " * 7
        self.assertEqual(self.local(text, 0)["editor"]["signal"], "not_strong")
        self.assertEqual(self.samples, [" it's 0 ok fine! " + "word " * 36])
        self.delta = 1292
        self.assertEqual(self.local(text, 1)["editor"]["signal"], "strong")
        self.delta = 0
        self.assertEqual(self.local(text, 0)["editor"]["reason"], "zero_delta")

    def test_length_limit_before_padding(self):
        text = "a " * 44 + "b" * 7912
        self.assertEqual(self.local(text, 0)["editor"]["delta"], 1291)
        self.assertEqual(self.local(text + "b", 0)["editor"]["reason"], "normalized_text_too_long")

    def test_last_window_and_independent_signal(self):
        for size, starts in [(160, []), (161, [2]), (240, [81]), (241, [81, 82])]:
            with self.subTest(size=size):
                self.delta = 1292
                report = self.local("☆ " * 121 + "word " * (size - 121), int(size > 160))
                self.assertEqual(report["editor"]["reason"], "too_few_normalized_words")
                self.assertEqual(report["editor"]["last_word"], 160)
                self.assertEqual(report["extra_window_count"], len(starts))
                self.assertEqual([(w["first_word"], w["last_word"], w["signal"])
                                  for w in report["extra_windows"]],
                                 [(n, n + 159, "strong") for n in starts])
        report = self.local("word " * 161, 1)
        self.assertEqual(report["extra_windows"][0]["signal"], "strong")
        self.delta = 1291
        self.assertEqual(self.local("word " * 161, 0)["extra_windows"], [])
        self.delta = 0
        self.assertEqual(self.local("word " * 161, 0)["extra_windows"][0]["reason"], "zero_delta")

    def test_missing_evidence(self):
        for text, reason in [(b"", "Empty"), ("123 日本語", "English"), (b"\xff", "decode")]:
            self.assertIn(reason, self.run_check(text, 2, "--fetch-font")["error"])
        with patch.dict(sys.modules, uharfbuzz=None):
            self.assertIn("uharfbuzz", self.run_check("word", 2, "--fetch-font")["error"])
        self.assertIn("SHA-256", self.run_check("word", 2, "--font", str(SOURCE))["error"])
        self.hb.Face.assert_not_called()
        self.https.assert_not_called()

    def test_fetch_is_fixed_bounded_and_verified(self):
        connection = self.https.return_value
        response = connection.getresponse.return_value.__enter__.return_value
        response.status = 200
        response.read1.side_effect = [b"invalid", b""]
        self.assertIn("SHA-256", self.run_check("private", 2, "--fetch-font")["error"])
        self.https.assert_called_once_with("slopsans.context.dev", timeout=10)
        connection.request.assert_called_once_with("GET", "/SlopSans.ttf")
        connection.close.assert_called_once()
        response.status = 302
        self.assertIn("302", self.run_check("private", 2, "--fetch-font")["error"])
        response.status = 200
        with patch.object(checker, "MAX_BYTES", 3):
            response.read1.side_effect = [b"abcd"]
            self.assertIn("size limit", self.run_check("private", 2, "--fetch-font")["error"])
        self.hb.Face.assert_not_called()

    def test_explicit_source_and_input_required(self):
        for args in [["-"], ["--fetch-font"], ["-", "--font", "path", "--fetch-font"]]:
            with self.subTest(args=args), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as failure:
                checker.main(args)
            self.assertEqual(failure.exception.code, 2)
        self.https.assert_not_called()
