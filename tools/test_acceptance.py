"""Controls for claims based on membership and identity, without client sessions."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
from runtime.acceptance import Status, compare_links


class LinkChecks(unittest.TestCase):
    def test_equal_totals_do_not_hide_swapped_destinations(self):
        expected = [("guide", "group"), ("example", "blog")]
        self.assertEqual(compare_links(expected=expected, observed=reversed(expected)).status, Status.CONFIRMED)
        wrong = compare_links(expected=expected, observed=[("example", "group"), ("guide", "blog")])
        self.assertEqual(wrong.status, Status.MISMATCH)
        self.assertEqual(wrong.missing, (("example", "blog"), ("guide", "group")))
        self.assertEqual(wrong.extra, (("example", "group"), ("guide", "blog")))

    def test_exclusion_accounts_for_one_occurrence_and_cannot_cover_another(self):
        a, b = ("a", "here"), ("b", "there")
        self.assertEqual(compare_links(expected=[a, a, b], observed=[a, a], excluded=[b]).status,
                         Status.CONFIRMED)
        wrong = compare_links(expected=[a, a, b], observed=[a, b], excluded=[b])
        self.assertEqual((wrong.status, wrong.missing, wrong.extra), (Status.MISMATCH, (a,), (b,)))
        self.assertEqual(compare_links(expected=[a], observed=[a, a, a]).extra, (a, a))

    def test_missing_source_and_invalid_data_cannot_pass_as_empty(self):
        row = ("a", "here")
        for expected, observed in (([], []), ([row], None), ([row], ["a"]), ([row], [("a",)]),
                                   ([row], [(" ", "here")]), ([()], [()]), ([row], "")):
            with self.subTest(expected=expected, observed=observed):
                self.assertEqual(compare_links(expected=expected, observed=observed).status, Status.UNKNOWN)
        self.assertEqual(compare_links(expected=[row], observed=[]).status, Status.MISMATCH)
