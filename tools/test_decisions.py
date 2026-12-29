"""Reproduce a missed edit through the next consumer, without sending anything."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
from runtime.acceptance import Status, compare_links
from runtime.decisions import Decision, Delivery, Revision


class ReceivingProject(unittest.TestCase):
    def setUp(self):
        self.versions = {"venues": "pilot", "clock": "UTC", "rate": "weekly", "allocation": "v1",
                         "locations": "v1", "hours": "v1", "calendar": "v1", "method": "v1"}
        self.read = self.versions.get
        self.venues = self.decide("venues", "locations")
        self.rate = self.decide("rate", "allocation", self.venues)
        self.hours = self.decide("clock", "hours")
        self.calendar = self.decide("rate", "calendar", self.rate, self.hours)

    def decide(self, rule, output, *requires):
        def revision(key):
            return Revision(key, self.read(key))
        return Decision(revision(rule), revision(output), revision("method"), Status.CONFIRMED, requires)

    def test_silent_edit_invalidates_only_dependent_results_including_downstream(self):
        handoff = Delivery(self.calendar)
        self.assertEqual(handoff.before_use(self.read).status, Status.CONFIRMED)
        self.versions["venues"] = "all"
        invalid = handoff.before_use(self.read)
        self.assertEqual(invalid.changed, (Revision("venues", "pilot"),))
        for item in (self.venues, self.rate, self.calendar):
            self.assertEqual(item.current(self.read).status, Status.UNKNOWN)
        self.assertEqual(self.hours.current(self.read).status, Status.CONFIRMED)
        old = [("guide", "blog")]
        required = old + [("guide", "group")]
        fresh = self.decide("venues", "locations")
        for rows, outcome in ((old, Status.MISMATCH), (required, Status.CONFIRMED)):
            venues = replace(fresh, outcome=compare_links(expected=required, observed=rows).status)
            rate = self.decide("rate", "allocation", venues)
            replacement = self.decide("rate", "calendar", rate, self.hours)
            self.assertEqual(replacement.current(self.read).status, outcome)
        self.assertEqual(handoff.before_use(self.read), invalid)

    def test_report_and_method_drift_or_lost_sources_never_restore_an_old_approval(self):
        for key in ("method", "allocation", "rate"):
            with self.subTest(key=key):
                versions = dict(self.versions)
                item = self.decide("rate", "allocation")
                versions[key] += "-edited"
                self.assertEqual(item.current(versions.get).changed[0].source, key)
                self.assertEqual(item.current(self.read).status, Status.UNKNOWN)
        del self.versions["venues"]
        self.assertEqual(self.calendar.current(self.versions.__getitem__).unavailable, ("venues",))
        for deps in (None, (self.venues,)):
            result = replace(self.hours, requires=deps)
            self.assertEqual(result.current(self.read).status, Status.UNKNOWN)

    def test_failed_delivery_and_unavailable_repair_stay_open_without_repeating_successes(self):
        letters, fixes = [], []
        prior = Delivery(self.calendar)
        self.versions["calendar"] = "v2"
        stale = prior.before_use(self.read)
        self.assertEqual(stale.status, Status.UNKNOWN)

        def unreachable(*args):
            raise OSError("offline")

        def deliver(original, correction):
            letters.append((original, correction.changed))
            return True

        def repair(original, correction):
            fixes.append(original.version)
            return True

        self.assertFalse(prior.follow_up(notify=unreachable, repair=repair))
        self.assertFalse(prior.delivered)
        self.assertFalse(prior.follow_up(notify=deliver))
        self.assertFalse(prior.follow_up(notify=deliver, repair=lambda *_: False))
        for _ in range(2):
            self.assertEqual(prior.before_use(self.read), stale)
            self.assertTrue(prior.follow_up(notify=deliver, repair=repair))
        self.assertEqual(letters, [(Revision("calendar", "v1"), stale.changed)])
        self.assertEqual(fixes, ["v1"])
        self.assertEqual(Delivery(self.calendar).before_use(self.read).status, Status.UNKNOWN)
