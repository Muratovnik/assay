"""Replay review handoffs at the hook boundary without launching a model."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import cli, handback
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
