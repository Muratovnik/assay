"""Use the client entry and committed blobs with no events or a different checkout."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_review_events as fixture
from test_review_events import BROAD, NARROW, PLAN, REPORT, ROOT, cli, launch


class ReviewStatus(unittest.TestCase):
    send = fixture.ReviewEvents.send
    worker = fixture.ReviewEvents.worker

    def setUp(self):
        fixture.ReviewEvents.setUp(self)
        self.env["ASSAY_REVIEW_EVENTS"] = "1"

    @classmethod
    def setUpClass(cls):
        project = tempfile.TemporaryDirectory()
        cls.addClassCleanup(project.cleanup)
        cls.root = Path(project.name)

        def git(*args, data=b""):
            return subprocess.check_output(
                ["git", *args], input=data, cwd=cls.root,
                env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            ).decode().strip()

        git("init", "--bare", "-q")
        stream = ""
        for i, (path, text) in enumerate([("draft.md", PLAN), ("docs/plans/one.md", PLAN),
                                          ("docs/plans/one.md", NARROW), ("docs/plans/two.md", NARROW)], 1):
            stream += f"commit refs/heads/plans\nmark :{i}\ncommitter Fixture <fixture@example.org> {i} +0000\n"
            stream += "data 4\ntest\n"
            if i == 2:
                stream += "D draft.md\n"
            stream += f"M 100644 inline {path}\ndata {len(text.encode())}\n{text}\n\n"
        git("fast-import", "--quiet", data=stream.encode())
        cls.base, cls.moved, cls.edited, cls.pair = git("rev-list", "--reverse", "plans").splitlines()

    def command(self, client, *, code=2, external=False, **changes):
        request = self.directory / "receiver.json"
        config = dict(repository=str(self.root), base=self.base, candidate=self.moved, plans="docs/plans",
                      session_id="s", job_id="job1")
        request.write_text(json.dumps({**config, **changes}), encoding="utf-8")
        args = ["review-status", "--client", client, "--input", str(request)]
        env = {**os.environ, **self.env}
        env.pop("ASSAY_HOOK_CONFIG", None)
        if external:
            run = subprocess.run([sys.executable, "-I", "-B", ROOT / "hooks/runtime/cli.py", *args],
                                 capture_output=True, env=env, check=False)
            self.assertEqual(code, run.returncode, run.stderr)
            return json.loads(run.stdout)
        with patch.dict(os.environ, env, clear=True), redirect_stdout(StringIO()) as out:
            self.assertEqual(code, cli.main(args), out.getvalue())
            return json.loads(out.getvalue())

    def deliver(self, client, text=PLAN, reply=BROAD):
        self.send(client, "SubagentStart", **self.worker(client))
        self.send(client, "PostToolUse", **launch(client, "Read this.\nAssay-Review: job1\n" + text))
        self.send(client, "SubagentStop", **self.worker(client), last_assistant_message=REPORT)
        self.send(client, "Stop", last_assistant_message=reply)

    def test_absence_without_launch_and_unrelated_change_are_distinct(self):
        result = self.command("codex")
        self.assertEqual("docs/plans/one.md", result["plans"][0]["path"])
        self.assertIsNone(result["plans"][0]["open"])
        self.assertFalse((self.directory / "review-events").exists())
        self.assertEqual("not_applicable", self.command("codex", plans="reports", code=0)["status"])
        for extra in (dict(candidate="HEAD"), dict(approved=True), dict(plans="../outside"),
                      dict(candidate="0" * 40), dict(resolved_ids=["R1"])):
            self.assertEqual("unknown", self.command("codex", **extra)["status"])

    def test_receive_both_clients_without_certifying_a_conclusion(self):
        for client, reply in (("codex", BROAD), ("claude", NARROW)):
            self.deliver(client, reply=reply)
            result = self.command(client, external=True, code=0)
            self.assertEqual("observed", result["status"])
            self.assertEqual([{"id": "R1", "kind": "limitation"}], result["plans"][0]["open"])
            self.assertEqual("unknown", result["acceptance"])
            self.assertNotIn(PLAN.strip(), json.dumps(result))
        revised = self.command("claude", base=self.moved, candidate=self.edited)
        self.assertEqual("document content changed", revised["plans"][0]["reason"])
        self.assertEqual("unknown", self.command("codex", session_id="other")["status"])
        self.env["ASSAY_REVIEW_EVENTS"] = "0"
        self.assertIsNone(self.command("codex")["plans"][0]["open"])

    def test_identical_text_in_two_plans_needs_two_assignments(self):
        self.deliver("codex", text=NARROW)
        result = self.command("codex", candidate=self.pair, job_id={"docs/plans/one.md": "job1"})
        self.assertEqual(["observed", "unknown"], [p["status"] for p in result["plans"]])
        ambiguous = self.command("codex", candidate=self.pair)
        self.assertEqual(["unknown"] * 2, [p["status"] for p in ambiguous["plans"]])

    def test_shortened_packet_or_disabled_observer_cannot_confirm(self):
        self.deliver("codex", text=PLAN[:-1])
        self.assertEqual("document content changed", self.command("codex")["plans"][0]["reason"])
        self.env["ASSAY_REVIEW_EVENTS"] = "0"
        self.deliver("claude")
        self.env["ASSAY_REVIEW_EVENTS"] = "1"
        self.assertEqual("unknown", self.command("claude")["status"])
