from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/distribution-planning"
check = runpy.run_path(str(SKILL / "scripts/calendar_check.py"))["main"]
INDEX = """item,venue,feed,rank,allowed,date
intro,forum,members,1,scheduled,
demo,forum,members,2,scheduled,
intro,mail,readers,1,scheduled,
demo,mail,readers,2,scheduled,
"""
PLAN = """item,venue,status,date,reason
demo,mail,scheduled,2030-01-08,
intro,forum,scheduled,2030-01-01,
intro,mail,scheduled,2030-01-01,
demo,forum,scheduled,2030-01-08,
"""


class CalendarTests(unittest.TestCase):
    def compare(self, index, plan, code, *messages):
        with TemporaryDirectory() as directory:
            inputs = [Path(directory) / name for name in ("expected.csv", "actual.csv")]
            for path, data in zip(inputs, (index, plan)):
                path.write_text(data, encoding="utf-8")
            errors = StringIO()
            with redirect_stderr(errors), redirect_stdout(StringIO()):
                result = check(list(map(str, inputs)))
            self.assertEqual(code, result, errors.getvalue())
            for message in messages:
                self.assertIn(message, errors.getvalue())
            return errors.getvalue()

    def test_equal_totals_do_not_hide_missing_extra_or_overlap(self):
        self.compare(INDEX, PLAN, 0)
        self.compare(INDEX, PLAN.replace("demo,mail", "other,mail"), 1,
                     "missing ('demo', 'mail')", "extra ('other', 'mail')")
        duplicate = PLAN.replace("demo,mail,scheduled,2030-01-08,", "intro,mail,excluded,,Budget")
        self.compare(INDEX, duplicate, 1, "duplicate ('intro', 'mail')", "missing ('demo', 'mail')")

    def test_feed_order_survives_reordering_rows_but_not_swapping_one_audience(self):
        swapped = PLAN.replace("demo,mail", "temp,mail").replace(
            "intro,mail", "demo,mail").replace("temp,mail", "intro,mail")
        errors = self.compare(INDEX, swapped, 1, "readers:", "must precede")
        self.assertNotIn("members:", errors)
        tied = PLAN.replace("demo,mail,scheduled,2030-01-08", "demo,mail,scheduled,2030-01-01")
        self.compare(INDEX, tied, 1, "readers:")
        self.compare(INDEX.replace("readers,2", "readers,1"), tied, 0)

    def test_fixed_dates_are_independent_of_order(self):
        fixed = INDEX.replace("members,1,scheduled,", "members,1,scheduled,2030-01-02")
        self.compare(fixed, PLAN, 1, "expected 2030-01-02, got 2030-01-01")

    def test_documented_example_and_explicit_pilot(self):
        guide = (SKILL / "references/access-and-timing.md").read_text(encoding="utf-8")
        index, plan = [part.split("```", 1)[0] for part in guide.split("```csv\n")[1:]]
        self.compare(index, plan, 0)
        pilot = plan.replace("excluded,,No video accepted", "remainder,,Trial cap")
        self.compare(index, pilot, 1, "remainder outside")
        self.compare(index.replace("excluded", "remainder"), pilot, 0)

    def test_missing_or_invalid_evidence_is_distinct(self):
        for index, plan in [
            ("", PLAN), (INDEX, PLAN.splitlines()[0]), (INDEX + INDEX.splitlines()[1], PLAN),
            (INDEX, PLAN.replace("2030-01-08", "2030-02-30")),
            (INDEX, PLAN.replace("scheduled", "deferred")),
            (INDEX, PLAN.replace("demo,mail", "demo,mail,extra")),
        ]:
            with self.subTest(index=index, plan=plan):
                self.compare(index, plan, 2)
