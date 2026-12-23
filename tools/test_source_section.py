"""Exercise the published source-section command with saved Markdown files."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/technical-writing/scripts/source_section.py"


class SourceSectionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "study notes.md"
        self.source.write_bytes(
            b"---\r\ntitle: Results\r\n---\r\n"
            b"# Results\r\n## [Run 1](one.md)\r\n### Time\r\n17 ms\r\n"
            b"\r\nRun 2\r\n-----\r\n### Time\r\n~~~\r\n## Example\r\n~~~\r\n24 ms\r\n"
        )

    def command(self, *args, status=0, flags=(), io_encoding="utf-8"):
        result = subprocess.run(
            [sys.executable, "-B", *flags, str(SCRIPT), self.source.name, *args],
            cwd=self.root, capture_output=True, encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": io_encoding},
        )
        self.assertEqual(status, result.returncode, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def draft(self, text):
        (self.root / "memo.md").write_text(text, encoding="utf-8")
        return "--check", "memo.md"

    def test_lookup_preserves_line_numbers_and_the_full_heading_path(self):
        result = self.command("15")
        for part in ("24 ms", "4  Results  #results", "9  Run 2  #run-2", "11  Time  #time-1"):
            self.assertIn(part, result)
        self.assertNotIn("Example", result)
        self.assertNotIn("Run 1", result)

    def test_real_adjacent_target_and_missing_target_refute_the_same_claim(self):
        for anchor in ("run-1", "time", "unknown", ""):
            with self.subTest(anchor=anchor):
                args = self.draft(f"[Run 2](study%20notes.md#{anchor})")
                self.command("15", *args, status=1)

    def test_each_occurrence_must_contain_its_own_result_in_document_order(self):
        args = self.draft(
            "`[example](study%20notes.md#time)`\n\n"
            "[A][one] [remote](https://example.org/study#time) "
            "![chart](study%20notes.md#time) [B](./study%20notes.md#time-1)\n\n"
            "[one]: study%20notes.md#run-1\n"
        )
        self.command("7", "15", *args)
        self.assertEqual(2, self.command("15", "7", *args, status=1).count("MISSES line"))
        self.command("15", *args, status=2)

    def test_case_code_and_repeated_or_numbered_headings_share_one_namespace(self):
        self.source.write_text("# Год\n## `A`\n## A\n## A-1\nvalue\n", encoding="utf-8")
        self.assertIn("#год", self.command("5", *self.draft("[v](study%20notes.md#a-1-1)")))

    def test_an_order_dependent_link_names_one_that_survives_a_new_section_above(self):
        older = "## 1.1\n### Fixes\nfirst\n\n## 1.0\n### Fixes\nsecond\n### Added\nthird\n"
        newer = "# Changelog\n## 1.2\n### Fixes\nzero\n\n" + older
        links = "[a](study%20notes.md#{}) [b](study%20notes.md#{}) [c](study%20notes.md#added)"
        self.source.write_text("# Changelog\n" + older, encoding="utf-8")
        by_order, by_release = links.format("fixes", "fixes-1"), links.format("11", "10")
        report = self.command("4", "8", "10", *self.draft(by_order))
        # Every link is right today, so the note leaves the verdict alone.
        self.assertEqual(2, report.count("is numbered by order"))
        self.assertIn("#11 keeps its place", report)
        self.assertIn("#10 keeps its place", report)
        self.assertNotIn("numbered by order", self.command("4", "8", "10", *self.draft(by_release)))
        self.source.write_text(newer, encoding="utf-8")
        self.command("8", "12", "14", *self.draft(by_release))
        self.assertEqual(2, self.command("8", "12", "14", *self.draft(by_order), status=1).count("MISSES line"))

    def test_an_order_dependent_link_without_a_fixed_heading_offers_none(self):
        self.source.write_text('# Fixes\nfirst\n\n<a id="old"></a>\n\n# Fixes\nsecond\n', encoding="utf-8")
        report = self.command("2", *self.draft("[a](study%20notes.md#fixes)"))
        self.assertIn("is numbered by order", report)
        self.assertNotIn("keeps its place", report)
        self.assertIn("#old keeps its place", self.command("7", *self.draft("[b](study%20notes.md#fixes-1)")))
        self.assertNotIn("numbered by order", self.command("7", *self.draft("[b](study%20notes.md#old)")))

    def test_unicode_evidence_preserves_the_link_verdict_on_a_legacy_code_page(self):
        self.source.write_text("# Before\n# После\nA → B\n", encoding="utf-8")
        for target, status in (("после", 0), ("before", 1)):
            with self.subTest(target=target):
                link = self.draft(f"[result](study%20notes.md#{target})")
                report = self.command("3", *link, status=status, io_encoding="cp1251")
                self.assertIn("A → B", report)
                self.assertIn("#после", report)

    def test_explicit_alias_only_belongs_to_the_immediately_following_section(self):
        self.source.write_text(
            '<a id="1.1"></a>\n\n# Release\nNew\n\n'
            "<a name='1.0'></a>\n\n# Release\nOld\n\n"
            '~~~\n<a id="fake"></a>\n~~~\n# Later\nOther\n', encoding="utf-8"
        )
        self.command("4", "9", *self.draft("[new](study%20notes.md#1.1) [old](study%20notes.md#1.0)"))
        result = self.command("9", *self.draft("[old](study%20notes.md#1.1)"), status=1)
        self.assertIn("Linked heading at line 3", result)
        self.command("15", *self.draft("[other](study%20notes.md#fake)"), status=1)

    def test_invalid_or_unreadable_evidence_never_passes(self):
        for line in ("0", "2", "8", "16", "250"):
            with self.subTest(line=line):
                self.command(line, status=2)
        self.command("15", "--check", "absent.md", status=2)
        self.assertIn("markdown-it-py", self.command("15", flags=("-I", "-S"), status=2))
        self.source.write_bytes(b"\xff")
        self.command("1", status=2)
