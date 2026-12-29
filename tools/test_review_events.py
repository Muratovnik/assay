"""Replay review handoffs at the hook boundary without launching a model."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import cli, handback, reports, review_events, state
from runtime.decisions import Revision
from test_handback import packet, returned, tool

PLAN = "An introductory series for every audience.\n"
REQUEST = "Review premises.\nAssay-Review: job1\n" + PLAN
REPORT = "R1: only the first audience has data.\nAssay-Reviewed: job1 full R1=limitation"
BROAD = "Caption corrected. All audiences qualify."
NARROW = "The evidence covers only the first audience."


def launch(client, message=REQUEST):
    if client == "codex":
        return dict(tool_name="spawn_agent", tool_use_id="call", tool_response={"agent_id": "a"},
                    tool_input=dict(agent_type="evidence-reviewer", message=message))
    return dict(tool_name="Agent", tool_use_id="call", tool_response={"agentId": "a"},
                tool_input=dict(subagent_type="assay:evidence-reviewer", prompt=message))


class ReviewEvents(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.env = {"PLUGIN_DATA": temporary.name}
        self.parent = dict(session_id="s", cwd=temporary.name, transcript_path="unused", turn_id="p")

    def send(self, client, name, *, denied=False, **fields):
        result, error = cli.process({**self.parent, "hook_event_name": name, **fields}, client, self.env)
        self.assertIsNone(error)
        self.assertEqual(result.get("hookSpecificOutput", {}).get("permissionDecision") == "deny", denied)
        return result

    def worker(self, client):
        return dict(agent_id="a", agent_type=("assay:" if client == "claude" else "") + "evidence-reviewer")

    def early(self, success=True):
        path = self.directory / "worker.jsonl"
        data = {"message": REPORT}
        entries = [packet(REQUEST), tool("SubagentHandback", data, "h"), returned("h", error=not success)]
        path.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")
        return {"agent_transcript_path": str(path)}

    def observe(self, client, name, *, now=100, **fields):
        review_events.observe({**self.parent, "hook_event_name": name, **fields}, client,
                              self.directory, clock=lambda: now)

    def read(self, client, *, now=101, job="job1", plan=PLAN):
        return review_events.read(self.directory, client=client, session_id=self.parent["session_id"],
                                  job_id=job, digest=hashlib.sha256(plan.encode()).hexdigest(), clock=lambda: now)

    def test_return_joined_to_launched_document_in_either_order(self):
        for client in ("claude", "codex"):
            manifest = "hooks.json" if client == "claude" else "codex.json"
            hooks = json.loads((ROOT / "hooks" / manifest).read_text(encoding="utf-8"))["hooks"]
            matcher = hooks["PostToolUse"][0]["matcher"]
            self.assertRegex(launch(client)["tool_name"], matcher)
            self.assertNotRegex("fake_spawn_agent", matcher)
            self.assertEqual(self.read(client)["status"], "unknown")
            worker = self.worker(client)
            self.observe(client, "SubagentStart", **worker)
            stop = dict(**worker, last_assistant_message=REPORT + " R2=question R3=mismatch")
            if client == "claude":
                self.observe(client, "SubagentStop", **stop)
            self.observe(client, "PostToolUse", **launch(client))
            if client == "codex":
                self.assertEqual(self.read(client)["status"], "unknown")
                self.observe(client, "SubagentStop", **stop)
            result = self.read(client)
            self.assertEqual(result["status"], "observed")
            notices = result["notices"]
            self.assertEqual(notices, [{"id": "R1", "kind": "limitation"}, {"id": "R2", "kind": "question"},
                                       {"id": "R3", "kind": "mismatch"}])
            review = Revision(f"{client}:s:job1", result["revision"])
            self.assertEqual(reports.outstanding(notices, review=review, decisions=("R2",)), notices)
            for answer in (BROAD, NARROW, REPORT):
                self.observe(client, "Stop", last_assistant_message=answer)
                self.assertEqual(self.read(client), result)
            self.assertEqual(self.read(client, job="another")["status"], "unknown")
            self.assertEqual(self.read(client, plan=PLAN.rstrip())["status"], "unknown")
            self.observe(client, "SubagentStop", **stop, now=200)
            self.observe(client, "PostToolUse", **launch(client), now=200)
            self.assertEqual(self.read(client, now=201), result)
            self.assertEqual(self.read(client, now=100 + state.TTL)["status"], "unknown")
        db, = (self.directory / "review-events").glob("*.sqlite3")
        content = db.read_bytes()
        for value in (PLAN, "job1", "first audience", "packet", str(self.directory)):
            self.assertNotIn(value.encode(), content)
        self.assertEqual(self.read("codex")["status"], "observed")
        self.assertEqual(db.read_bytes(), content)

    def test_unmatched_and_untrusted_reports(self):
        self.assertEqual(self.read("codex")["status"], "unknown")
        self.assertEqual(list(self.directory.iterdir()), [])
        for client in ("codex", "claude"):
            for case in ("foreign", "session", "missing", "no start", "fake", "failed", "late", "truncated",
                         "conflict", "same job", "wrong role", "wrong launch", "bad response", "another job",
                         "changed report", "restart"):
                with self.subTest(client=client, case=case):
                    self.parent["session_id"] = case
                    worker = self.worker(client)
                    if case != "no start":
                        self.observe(client, "SubagentStart", **worker)
                    assignment = launch(client, REQUEST[:-1] if case == "truncated" else REQUEST)
                    if case == "failed":
                        assignment["tool_response"]["is_error"] = True
                    if case == "bad response":
                        assignment["tool_response"] = {"output": REPORT}
                    if case == "wrong launch":
                        assignment["tool_input"].update(agent_type="worker", subagent_type="worker")
                    if case != "missing":
                        self.observe(client, "PostToolUse", **assignment)
                    if case == "late":
                        self.observe(client, "Stop", last_assistant_message=BROAD)
                    if case == "foreign":
                        worker["agent_id"] = "b"
                    if case == "wrong role":
                        worker["agent_type"] = "other:evidence-reviewer"
                    if case == "session":
                        worker["session_id"] = "elsewhere"
                    message = REPORT.replace("job1", "job2") if case == "another job" else REPORT
                    self.observe(client, "Stop" if case == "fake" else "SubagentStop",
                                 **worker, last_assistant_message=message)
                    if case == "conflict":
                        self.observe(client, "SubagentStop", **worker, last_assistant_message=REPORT + " R2=question")
                    if case == "changed report":
                        self.observe(client, "SubagentStop", **worker, last_assistant_message="New version " + REPORT)
                    if case == "restart":
                        self.observe(client, "SessionStart", source="resume")
                    if case == "same job":
                        field = "agent_id" if client == "codex" else "agentId"
                        self.observe(client, "PostToolUse", **{**assignment, "tool_response": {field: "b"}})
                    self.assertEqual(self.read(client)["status"], "unknown")

    def test_eviction_and_store_failure_do_not_preserve_a_positive_observation(self):
        from unittest.mock import patch
        worker = self.worker("codex")
        self.observe("codex", "SubagentStart", **worker)
        self.observe("codex", "PostToolUse", **launch("codex"))
        self.observe("codex", "SubagentStop", **worker, last_assistant_message=REPORT)
        self.assertEqual(self.read("codex")["status"], "observed")
        with patch.object(state, "MAX_OWN_RECORDS", 1):
            self.observe("codex", "SubagentStart", **{**worker, "agent_id": "b"})
        self.assertEqual(self.read("codex")["status"], "unknown")
        db, = (self.directory / "review-events").glob("*.sqlite3")
        db.write_bytes(b"bad database")
        self.assertEqual(self.read("codex")["status"], "unknown")

    def test_early_handback_needs_a_matching_success(self):
        worker = self.worker("claude")
        for success in (True, False):
            self.parent["session_id"] = str(success)
            self.observe("claude", "SubagentStart", **worker)
            self.observe("claude", "PostToolUse", **launch("claude"))
            self.observe("claude", "PreToolUse", **worker, tool_name="SubagentHandback", tool_input={"message": REPORT})
            self.assertEqual(self.read("claude")["status"], "unknown")
            self.observe("claude", "SubagentStop", **worker, **self.early(success), last_assistant_message="Done.")
            self.assertEqual(self.read("claude")["status"], "observed" if success else "unknown")

    def test_explicit_none_requires_complete_scope_and_valid_footer(self):
        for i, body in enumerate(("full none", "partial none", "full", "full R1=question R1=mismatch",
                                  "full R2=unknown", "full none\nR1=limitation", "full R1=question\n" + REPORT, "")):
            self.parent["session_id"] = str(i)
            worker = self.worker("codex")
            self.observe("codex", "SubagentStart", **worker)
            self.observe("codex", "PostToolUse", **launch("codex"))
            self.observe("codex", "SubagentStop", **worker, last_assistant_message=(
                "Assay-Reviewed: job1 " + body if body else ""))
            result = self.read("codex")
            self.assertEqual(result["status"], "observed" if i == 0 else "unknown", body)
            self.assertEqual(result["notices"], [])

    def test_chat_does_not_decide_whether_the_parent_kept_the_limitation(self):
        for client in ("codex", "claude"):
            for case in ("normal", "narrow", "early", "empty", "foreign", "late", "missing", "ordinary"):
                with self.subTest(client=client, case=case):
                    self.parent["session_id"] = case
                    self.send(client, "UserPromptSubmit", prompt="Hello" if case == "ordinary" else "Review needed")
                    worker = self.worker(client)
                    if case not in ("missing", "ordinary"):
                        self.send(client, "SubagentStart", **worker)
                        self.send(client, "PostToolUse", **launch(client))
                        if case == "early":
                            if client == "claude":
                                worker.update(self.early())
                                self.assertTrue(handback.handed_back(dict(hook_event_name="SubagentStop", **worker)))
                            else:
                                self.send(client, "PreToolUse", **worker, tool_name="send_message", denied=True,
                                          tool_input={"message": REPORT})
                        if case == "foreign":
                            worker["agent_id"] = "other"
                        if case != "late":
                            message = "" if case in ("early", "empty") else REPORT
                            self.send(client, "SubagentStop", **worker, last_assistant_message=message)
                    self.send(client, "PreToolUse", tool_name="read_file", tool_input={"path": "plan.md"})
                    answer = NARROW if case == "narrow" else BROAD
                    self.assertEqual(self.send(client, "Stop", last_assistant_message=answer), {})
                    if case == "late":
                        self.send(client, "SubagentStop", **worker, last_assistant_message=REPORT)


if __name__ == "__main__":
    unittest.main()
