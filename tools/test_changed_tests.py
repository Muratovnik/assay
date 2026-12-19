"""Claude test note: an edit that changes an existing test file asks once per agent for the `Tests changed` line."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import activation, changed_tests
from runtime.cli import process

# Relative to the event's working directory: the system's temporary directory is a scratch path,
# and the note, like the mid-turn note, ignores files there by the path the call names.
TEST = "tests/test_app.py"
OLD = "def test_parse():\n    assert parse('1') == 1\n\n\ndef test_empty():\n    assert parse('') is None\n"
MARK = "Assay test note"


class NoteTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name) / "work"
        self.data = Path(temporary.name) / "data"
        self.file(TEST, OLD)

    def file(self, name, content):
        path = self.work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def environment(self, **options):
        if not options:
            return {"CLAUDE_PLUGIN_DATA": str(self.data)}
        path = self.data.parent / "hooks.json"
        path.write_text(json.dumps({**options, "state_dir": str(self.data)}), encoding="utf-8")
        return {"ASSAY_HOOK_CONFIG": str(path)}

    def pre(self, tool="Edit", data=None, path=TEST, **extra):
        data = {"old_string": "    assert parse('1') == 1", "new_string": "    assert parse('1') == 2"} if data is None else data
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return {"session_id": "s1", "cwd": str(self.work), "hook_event_name": "PreToolUse", "tool_name": tool,
                "tool_input": {key: path, **data}, "prompt_id": "p1", **extra}

    def run_event(self, event, environment=None, client="claude"):
        output, error = process(event, client, self.environment() if environment is None else environment)
        self.assertIsNone(error)
        return output

    def context(self, output):
        return output.get("hookSpecificOutput", {}).get("additionalContext", "")

    def test_the_activation_list_matches_the_module(self):
        self.assertEqual(changed_tests.RULE, activation.TEST_CHANGE_NOTE)
        self.assertTrue(activation.load_rules(ROOT)[0].test_change_note)
        self.assertFalse(activation.load_rules(ROOT, disabled_rules=[changed_tests.RULE])[0].test_change_note)
        # The note names a report line, not a skill to load, so the skill check does not carry it.
        self.assertTrue(activation.load_rules(ROOT, disabled_rules=["skill-check"])[0].test_change_note)

    def test_a_changing_edit_gets_the_note_once_per_agent(self):
        text = self.context(self.run_event(self.pre()))
        self.assertIn(MARK + ": this call changes or removes existing lines of a test file (test_app.py).", text)
        self.assertIn("`Tests changed: <tests> — <why>`", text)
        self.assertNotIn(str(self.work), text)
        self.assertLessEqual(len(text[text.index(MARK):]), 360)
        # The next changing edit of the same agent, whatever its tool, gets nothing.
        self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(prompt_id="p2"))))
        self.assertNotIn(MARK, json.dumps(self.run_event(self.pre("Write", {"content": "x = 1\n"}))))
        # Each subagent of the session gets its own note.
        self.assertIn(MARK, self.context(self.run_event(self.pre(agent_id="a1"))))
        self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(agent_id="a1"))))
        self.assertIn(MARK, self.context(self.run_event(self.pre(agent_id="a2"))))
        # Another session starts again.
        self.assertIn(MARK, self.context(self.run_event(self.pre(session_id="s2"))))

    def test_each_write_tool_that_drops_or_changes_a_line_counts(self):
        cases = {
            "removal": ("Edit", {"old_string": OLD, "new_string": OLD.split("\n\n\n")[0] + "\n"}),
            "changed line in replace_all": ("Edit", {"old_string": "parse(", "new_string": "parse_value(",
                                                     "replace_all": True}),
            "a repeated line kept once": ("Edit", {"old_string": "x\nx\n", "new_string": "x\n"}),
            "one changing edit of several": ("MultiEdit", {"edits": [
                {"old_string": "def test_parse():", "new_string": "def test_parse():\n    \"\"\"Parses.\"\"\""},
                {"old_string": "    assert parse('') is None", "new_string": "    assert parse('') == 0"}]}),
            "a rewrite": ("Write", {"content": "def test_parse():\n    assert parse('1') == 1\n"}),
            "a replaced cell": ("NotebookEdit", {"cell_id": "c1", "new_source": "x = 1"}),
            "a deleted cell": ("NotebookEdit", {"cell_id": "c1", "edit_mode": "delete", "new_source": ""}),
        }
        self.file("tests/test_cells.ipynb", "{}")
        for number, (label, (tool, data)) in enumerate(cases.items()):
            path = "tests/test_cells.ipynb" if tool == "NotebookEdit" else TEST
            with self.subTest(label):
                self.assertIn(MARK, self.context(self.run_event(self.pre(tool, data, path, session_id=f"s{number}"))))

    def test_a_pure_addition_gets_no_note_and_leaves_the_note_for_a_change(self):
        added = "\n\ndef test_blank():\n    assert parse(' ') is None\n"
        cases = {
            "an anchored addition": ("Edit", {"old_string": "def test_empty():",
                                              "new_string": "def test_spaces():\n    pass\n\n\ndef test_empty():"}),
            "blank lines only": ("Edit", {"old_string": "\n\n", "new_string": "\n"}),
            "trailing spaces only": ("Edit", {"old_string": "def test_empty():  ", "new_string": "def test_empty():"}),
            "additions in each edit": ("MultiEdit", {"edits": [
                {"old_string": "def test_parse():", "new_string": "@cases\ndef test_parse():"}]}),
            "a rewrite that keeps every line": ("Write", {"content": OLD + added}),
            "an inserted cell": ("NotebookEdit", {"cell_id": "c1", "edit_mode": "insert", "new_source": "x = 1"}),
        }
        self.file("tests/test_cells.ipynb", "{}")
        for label, (tool, data) in cases.items():
            path = "tests/test_cells.ipynb" if tool == "NotebookEdit" else TEST
            with self.subTest(label):
                self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(tool, data, path))))
        self.assertIn(MARK, self.context(self.run_event(self.pre())))

    def test_a_file_created_in_the_session_gets_no_note_for_any_agent(self):
        new = "tests/test_new.py"
        self.assertNotIn(MARK, json.dumps(self.run_event(self.pre("Write", {"content": OLD}, new, agent_id="a1"))))
        self.file(new, OLD)  # The write ran.
        for agent in ("a1", None):
            with self.subTest(agent=agent):
                self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(path=new, agent_id=agent))))
        # The created file did not use up the note for an existing one.
        self.assertIn(MARK, self.context(self.run_event(self.pre())))

    def test_a_file_that_is_not_a_test_gets_no_note(self):
        self.file("src/app.py", OLD)
        self.file("tmp/tests/test_probe.py", OLD)
        for path in ("src/app.py", "tmp/tests/test_probe.py", "node_modules/pkg/tests/test_x.py"):
            with self.subTest(path=path):
                self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(path=path))))
        # A fixture under a test directory and an interface test are tests.
        for number, path in enumerate(("tests/fixtures/expected.json", "web/Panel.test.tsx")):
            self.file(path, "{\n  \"a\": 1\n}\n")
            with self.subTest(path=path):
                output = self.run_event(self.pre(data={"old_string": "\"a\": 1", "new_string": "\"a\": 2"}, path=path,
                                                 session_id=f"f{number}"))
                self.assertIn(MARK, self.context(output))

    def test_the_skill_note_of_the_same_call_is_kept_in_either_form(self):
        text = self.context(self.run_event(self.pre()))
        self.assertIn("Assay skill note: this call edits a test file (test_app.py)", text)
        self.assertIn(MARK, text)
        environment = self.environment(skill_note_form="deny")
        output = self.run_event(self.pre(session_id="s2"), environment)["hookSpecificOutput"]
        self.assertEqual("deny", output["permissionDecision"])
        self.assertIn(MARK, output["permissionDecisionReason"])
        self.assertIn("assay:test-writing", output["permissionDecisionReason"])
        # The repeated call passes, and neither note comes again.
        self.assertEqual({}, self.run_event(self.pre(session_id="s2"), environment))

    def test_codex_a_disabled_rule_or_skill_and_no_state_get_nothing(self):
        output, _ = process(self.pre(), "codex", self.environment())
        self.assertNotIn(MARK, json.dumps(output))
        for environment in (self.environment(disabled_rules=[changed_tests.RULE]),
                            self.environment(disabled_skills=["skill/code-change"]), {}):
            with self.subTest(environment=environment):
                self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(), environment)))
        for name in ("PostToolUse", "Stop"):
            self.assertNotIn(MARK, json.dumps(self.run_event({**self.pre(), "hook_event_name": name})))
        self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(session_id=""))))
        # The note still comes after all of these.
        self.assertIn(MARK, self.context(self.run_event(self.pre())))


if __name__ == "__main__":
    unittest.main()
