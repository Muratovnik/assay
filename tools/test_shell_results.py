from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from hook_material import material as shipped
from runtime import receipts
from runtime.shell_results import finish, material

SKILL = ("test-writing", None)
REF = ("test-writing", "boundary-choices.md")
PATH = "skills/test-writing/SKILL.md"
COMMAND = f"cat {PATH}; Get-Content " + r"C:\cache\skills\test-writing\references\boundary-choices.md"
EXIT = "Exit code: 0\nWall time: 0.1 seconds\nOutput:\n"


def event(response, **changes):
    return {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": COMMAND},
            "session_id": "host", "tool_response": response, **changes}


class ShellCompletion(unittest.TestCase):
    def test_separate_status_survives_printed_headers(self):
        for tool, field, code, output in (("exec_command", "cmd", "exit_code", "output"),
                                         ("PowerShell", "command", "exitCode", "stdout")):
            result = finish(event({code: 7, output: EXIT + "ok"}, tool_name=tool, tool_input={field: COMMAND}))
            self.assertEqual((7, EXIT + "ok", True), (result.status, result.output, result.structured))

    def test_only_whole_native_envelopes_give_indications(self):
        chunk = ("Chunk ID: a-b\nWall time: 1 seconds\nProcess exited with code -1\n"
                 "Original token count: 5\nFinal output:\n")
        encoded = json.dumps({"metadata": {"exit_code": 0, "duration_seconds": 0.3}, "output": "text"})
        for response, code in ((EXIT.replace("\n", "\r\n") + "text", 0), (chunk + "text", -1), (encoded, 0)):
            result = finish(event(response))
            self.assertEqual((code, "text", False), (result.status, result.output, result.structured))
        for response in ("ok", "Exit code: 0\nOutput:\ntext", "prefix\n" + EXIT, encoded + "x",
                         "Chunk ID: a-b\nWall time: 1 seconds\nProcess running with session ID 12\nOutput:\n",
                         '{"metadata":{"exit_code":1,"exit_code":0},"output":"text"}',
                         {"stdout": EXIT}, {"output": EXIT, "success": True}):
            self.assertIsNone(finish(event(response)), response)

    def test_uncertain_or_unfinished_calls(self):
        ok = {"exit_code": 0, "output": "text"}
        for extra in ({"exit_code": False}, {"exitCode": "0"}, {"metadata": {"exit_code": 1}},
                      {"metadata": None}, {"stdout": "other"}, {"output": []}, {"session_id": 0},
                      {"metadata": {"status": "pending"}}, {"is_error": True}, {"error": "denied"},
                      {"success": False}, {"interrupted": True}, {"cancelled": True}):
            self.assertIsNone(finish(event(ok | extra)), extra)
        for extra in ({"hook_event_name": "PreToolUse"}, {"tool_name": "shell"}, {"tool_name": []},
                      {"tool_input": {"cmd": "other", "command": COMMAND}},
                      {"tool_input": None}, {"tool_input": {"cmd": COMMAND}}, {"denied": True},
                      {"tool_input": {"command": COMMAND, "run_in_background": True}}):
            self.assertIsNone(finish(event(ok, **extra)), extra)


class ShellMaterial(unittest.TestCase):
    def test_each_complete_source_counts_only_for_its_requested_path(self):
        skill = shipped("test-writing")
        ref = shipped("test-writing", "references/boundary-choices.md")
        wanted = {SKILL, REF}
        both = (skill + "\n" + ref).replace("\n", "\r\n")
        result = finish(event({"metadata": {"exit_code": 0}, "output": both}))
        self.assertTrue(result.structured)
        expected = {key: receipts.revision(receipts.source(*key)) for key in wanted}
        self.assertEqual(expected, material(COMMAND, result, wanted))
        self.assertEqual({REF: expected[REF]}, material(COMMAND, result, {REF}))
        self.assertEqual({SKILL: expected[SKILL]}, material("cat " + PATH, result, wanted))
        for path in ("other" + PATH, PATH + ".old", "$unknown"):
            self.assertEqual({}, material("cat " + path, result, wanted))
        partial = finish(event(EXIT + skill + "\n" + ref[:-80]))
        self.assertEqual({SKILL: expected[SKILL]}, material(COMMAND, partial, wanted))

    def test_path_echo_stale_cut_and_failure(self):
        skill = shipped("test-writing")
        for output, status in ((PATH, 0), (skill.replace("##", "###"), 0), (skill[:-80], 0), (skill, 1)):
            result = finish(event({"exitCode": status, "stdout": output}))
            self.assertEqual({}, material(COMMAND, result, {SKILL}))
        self.assertEqual({}, material("echo " + PATH, finish(event(PATH)), {SKILL}))
