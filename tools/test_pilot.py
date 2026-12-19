from dataclasses import replace
from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/skill-evaluation/scripts"))
try:
    from pilot import Claude, Exposure, Series, Skill, require_calibration, require_match
finally:
    sys.path.pop(0)


CLIENT = Claude("claude-primary", "low", "dontAsk", 3)
SIDE = "claude-haiku-5-5"
CAP = Decimal("0.40")


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.series = Series(CLIENT, budget=Decimal("0.70"), sessions=2)
        self.transcript = dict(effort=["low"], perTurnEffort=[], models=[CLIENT.model], advisorModel=[])
        self.call = dict(type="tool_use", id="a", name="WebSearch")
        self.message = dict(model=CLIENT.model, content=[self.call])
        self.side = dict(inputTokens=11, cacheCreationInputTokens=2, cacheReadInputTokens=3,
                         outputTokens=4, webSearchRequests=1, costUSD=0.1)
        self.usage = {CLIENT.model: dict(self.side, webSearchRequests=0, costUSD=0.2), SIDE: self.side}
        self.events = [
            dict(type="system", subtype="init", model=CLIENT.model, permissionMode="dontAsk", session_id="s"),
            dict(type="assistant", message=self.message, session_id="s"),
            dict(type="result", subtype="success", is_error=False, total_cost_usd=0.3,
                 modelUsage=self.usage, session_id="s")]

    def replay(self, args, env, reserve):
        self.assertEqual(reserve, CAP)
        self.assertNotIn("--max-budget-usd", args)
        self.assertEqual(env["CLAUDE_CODE_DISABLE_ADVISOR_TOOL"], "1")
        for flag, value in [("--model", CLIENT.model), ("--effort", "low"), ("--permission-mode", "dontAsk")]:
            self.assertEqual(args[args.index(flag) + 1], value)
        return iter(self.events), self.transcript

    def test_exact_reserve_and_session_limit(self):
        self.events.insert(2, self.events[1])
        self.assertEqual(self.series.run(self.replay, enforced_max=CAP)[SIDE], self.side)
        self.assertEqual(self.series.remaining, CAP)
        for event in self.events:
            event["session_id"] = "next"
        self.series.run(self.replay, enforced_max=CAP)
        self.assertEqual(self.series.token_totals, dict(inputTokens=44, cacheCreationInputTokens=8,
                                                       cacheReadInputTokens=12, outputTokens=16))
        with self.assertRaises(ValueError):
            self.series.run(self.fail, enforced_max=Decimal("0.01"))

    def test_totals_count_each_accepted_session_once(self):
        self.events.insert(2, self.events[1])
        self.usage[CLIENT.model].update(inputTokens=13, cacheCreationInputTokens=5,
                                        cacheReadInputTokens=7, outputTokens=9)
        self.series.run(self.replay, enforced_max=CAP)
        expected = dict(inputTokens=24, cacheCreationInputTokens=7, cacheReadInputTokens=10, outputTokens=13)
        self.assertEqual(self.series.token_totals, expected)
        self.side["inputTokens"] = 100
        with self.assertRaisesRegex(ValueError, "repeated"):
            self.series.run(self.replay, enforced_max=CAP)
        self.assertEqual(self.series.token_totals, expected)

    def test_failed_or_missing_receipt_locks_series(self):
        self.events.pop()
        with self.assertRaises(ValueError):
            self.series.run(self.replay, enforced_max=CAP)
        self.assertEqual(self.series.remaining, Decimal("0.30"))
        self.assertEqual(self.series.token_totals, dict(inputTokens=0, cacheCreationInputTokens=0,
                                                       cacheReadInputTokens=0, outputTokens=0))
        with self.assertRaises(ValueError):
            self.series.run(self.fail, enforced_max=Decimal("0.01"))

    def test_budget_checked_before_and_after(self):
        for cap in ("0.71", "0", "NaN"):
            with self.assertRaises(ValueError):
                self.series.run(self.fail, enforced_max=Decimal(cap))
        with self.assertRaisesRegex(ValueError, "exceeded"):
            self.series.run(lambda *_: (self.events, self.transcript), enforced_max=Decimal("0.29"))

    def test_unattributed_usage_stops(self):
        for obj, key, wrong in [(self.call, "name", "Read"), (self.message, "model", SIDE),
                                (self.side, "webSearchRequests", 0), (self.side, "webSearchRequests", 2),
                                (self.side, "costUSD", -1), (self.side, "inputTokens", False),
                                (self.events[0], "permissionMode", "auto"),
                                (self.transcript, "advisorModel", ["extra"]),
                                (self.transcript, "perTurnEffort", ["high"])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                old, obj[key] = obj[key], wrong
                try:
                    CLIENT.inspect(self.events, self.transcript)
                finally:
                    obj[key] = old
        self.usage["other"] = self.usage.pop(SIDE)
        with self.assertRaisesRegex(ValueError, "unnamed"):
            CLIENT.inspect(self.events, self.transcript)

    def test_no_inherited_mode_or_model(self):
        for fields in [dict(permission="auto"), dict(permission=""), dict(model=""),
                       dict(model="claude-"), dict(effort="")]:
            with self.assertRaises(ValueError):
                replace(CLIENT, **fields).launch()


class CalibrationTests(unittest.TestCase):
    tasks = {"move": dict(original="one", alternative="two", shortcut="three", incomplete="four")}
    scores = [("move", "two", "pass"), ("move", "four", "unknown"),
              ("move", "three", "fail"), ("move", "one", "pass")]

    def test_equivalent_route_and_unrelated_visible_input(self):
        require_calibration(self.tasks, reversed(self.scores), visible=["brief"])

    def test_equal_counts_cannot_hide_a_replacement_or_false_acceptance(self):
        for bad in [("move", "other", "pass"), ("rename", "one", "pass"),
                    self.scores[0], ("move", "one", "unknown")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                require_calibration(self.tasks, self.scores[:-1] + [bad], visible=[])
        for i in (1, 2):
            scores = self.scores.copy()
            scores[i] = (*scores[i][:2], "pass")
            with self.assertRaises(ValueError):
                require_calibration(self.tasks, scores, visible=[])

    def test_no_credit_for_leaks_or_incomplete_tasks(self):
        for tasks, rows, visible in [
                ({}, [], []), (self.tasks, [], []), (self.tasks, self.scores, ["three"]),
                (self.tasks, self.scores[:-1], []), ({"move": {}}, [], []),
                ({"move": dict(self.tasks["move"], alternative="one")}, self.scores, []),
                (dict(self.tasks, copy=self.tasks["move"]), self.scores, [])]:
            with self.subTest(tasks=tasks, visible=visible), self.assertRaises(ValueError):
                require_calibration(tasks, rows, visible=visible)


class ExposureTests(unittest.TestCase):
    def test_aliases_are_local_to_each_catalog(self):
        skill = Skill("review", "r0/review/SKILL.md", "review changes", b"rules", True)
        a = Exposure("m", "low", "plan", {"r0": "C:/skills"}, (skill,))
        b = replace(a, roots={"r5": "C:\\skills"}, skills=(replace(skill, path="r5/review/SKILL.md"),))
        require_match(a, b)
        for missing in ("", "  "):
            for incomplete in (replace(a, roots={"r0": missing}),
                               replace(a, skills=(replace(skill, description=missing),))):
                with self.assertRaises(ValueError):
                    require_match(incomplete, incomplete)
        for fields in [dict(name="extra"), dict(description="new"), dict(active=False),
                       dict(content=b"new rules"), dict(path="r0/other/SKILL.md")]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                require_match(a, replace(a, skills=(replace(skill, **fields),)))
        for fields in [dict(skills=()), dict(skills=(skill, skill)), dict(roots={}), dict(effort="high")]:
            with self.assertRaises(ValueError):
                require_match(a, replace(a, **fields))
