"""Claude test note: an edit that changes an existing test file asks once per agent for the `Tests changed` line."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import activation, changed_tests
from runtime.cli import process
from hook_material import failed_read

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
        self.calls = 0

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
        self.calls += 1
        data = {"old_string": "    assert parse('1') == 1", "new_string": "    assert parse('1') == 2"} if data is None else data
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return {"session_id": "s1", "cwd": str(self.work), "hook_event_name": "PreToolUse", "tool_name": tool,
                "tool_input": {key: path, **data}, "tool_use_id": f"call-{self.calls}", "prompt_id": "p1", **extra}

    def post(self, event, **extra):
        data = event["tool_input"]
        path = data.get("file_path", data.get("notebook_path"))
        response = {"filePath": path}
        if event["tool_name"] == "NotebookEdit":
            response = {"notebookPath": path, "editMode": data.get("edit_mode", "replace")}
        return {**event, "hook_event_name": "PostToolUse", "tool_response": response, **extra}

    def test_failed_attempt_does_not_consume_the_note(self):
        wrong = self.pre(data={"old_string": "missing", "new_string": "replacement"})
        self.assertNotIn(MARK, json.dumps(self.run_event(wrong)))
        self.run_event({**wrong, "hook_event_name": "PostToolUseFailure", "error": "missing"})
        event = self.pre()
        self.assertNotIn(MARK, json.dumps(self.run_event(event)))
        self.file(TEST, OLD.replace("== 1", "== 2"))
        self.assertIn(MARK, self.context(self.run_event(self.post(event))))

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

    def success(self, event, environment=None):
        data = event["tool_input"]
        path = data.get("file_path", data.get("notebook_path"))
        file = self.work / path
        before = file.read_text(encoding="utf-8") if file.exists() else None
        self.assertNotIn(MARK, json.dumps(self.run_event(event, environment)))
        if event["tool_name"] == "Write":
            result = data["content"]
        elif event["tool_name"] == "NotebookEdit":
            result = json.dumps(data)
        else:
            result = before
            for edit in data.get("edits", [data]):
                self.assertIn(edit["old_string"], result)
                result = result.replace(edit["old_string"], edit["new_string"], -1 if edit.get("replace_all") else 1)
        self.file(path, result)
        post = self.post(event)
        if event["tool_name"] == "Write":
            post["tool_response"].update(type="create" if before is None else "update", originalFile=before)
        output = self.run_event(post, environment)
        if before is not None:
            self.file(path, before)
        return output

    def test_failed_unpaired_and_repeated_results(self):
        for result in ({"hook_event_name": "PostToolUseFailure", "error": "failed"},
                       {"tool_response": "failed"}, {"tool_response": None}, {"tool_response": {}},
                       {"tool_response": {"filePath": TEST, "success": False}},
                       {"tool_response": {"filePath": TEST, "is_error": True}},
                       {"tool_response": {"filePath": "another.py"}}, {"is_error": True}, {"cancelled": True},
                       {"timedOut": True}, {"status": "aborted"}, {"is_interrupt": True}, {"running": True},
                       {"tool_input": {"file_path": TEST, "old_string": "oops", "new_string": "changed"}}):
            with self.subTest(result=result):
                event = self.pre()
                self.run_event(event)
                self.file(TEST, OLD.replace("== 1", "== 2"))
                self.assertNotIn(MARK, json.dumps(self.run_event(self.post(event, **result))))
                self.assertNotIn(MARK, json.dumps(self.run_event(self.post(event))))
                self.file(TEST, OLD)
        event = self.pre()
        self.run_event(event)
        self.assertNotIn(MARK, json.dumps(self.run_event(self.post(event))))
        event = self.pre()
        self.run_event(event)
        self.file(TEST, OLD.replace("== 1", "== 2"))
        for mismatch in ({"tool_use_id": "unpaired"}, {"session_id": "other"}, {"agent_id": "other"},
                         {"agent_type": "helper"}, {"prompt_id": "later"}):
            self.assertNotIn(MARK, json.dumps(self.run_event(self.post(event, **mismatch))))
        self.assertIn(MARK, self.context(self.run_event(self.post(event))))
        self.assertNotIn(MARK, json.dumps(self.run_event(self.post(event))))

    def test_conflicting_call_ids_and_nested_failure_never_confirm_an_edit(self):
        first = self.pre()
        second = self.pre(data={"old_string": "== 1", "new_string": "== 3"}, tool_use_id=first["tool_use_id"])
        for action in (first, second, second):
            self.run_event(action)
        self.file(TEST, OLD.replace("== 1", "== 3"))
        self.assertNotIn(MARK, self.context(self.run_event(self.post(second))))
        self.file(TEST, OLD)
        event = self.pre()
        self.run_event(event)
        self.file(TEST, OLD.replace("== 1", "== 2"))
        failure = {"filePath": TEST, "metadata": {"exit_code": 1}}
        self.assertNotIn(MARK, self.context(self.run_event(self.post(event, tool_response=failure))))
        self.file(TEST, OLD)
        event = self.pre()
        self.run_event(event)
        self.run_event(event)
        self.file(TEST, OLD.replace("== 1", "== 2"))
        self.assertIn(MARK, self.context(self.run_event(self.post(event))))

    def test_failed_create_does_not_hide_an_existing_test(self):
        path = "tests/test_failed.py"
        event = self.pre("Write", {"content": OLD}, path)
        self.run_event(event)
        self.run_event({**event, "hook_event_name": "PostToolUseFailure", "error": "denied"})
        self.file(path, OLD)
        self.assertIn(MARK, self.context(self.success(self.pre(path=path))))

    def test_receipts_survive_other_agents_until_expiry(self):
        now = 0

        def edit(agent):
            event = self.pre(agent_id=agent)
            self.file(TEST, OLD)
            changed_tests.checked(event, {"code-change"}, self.data, clock=lambda: now)
            self.file(TEST, OLD.replace("== 1", "== 2"))
            return self.context(changed_tests.checked(self.post(event), {"code-change"}, self.data, clock=lambda: now))

        self.assertIn(MARK, edit("first"))
        for index in range(129):
            now += 1
            self.assertIn(MARK, edit(f"worker-{index}"))
        self.assertNotIn(MARK, edit("first"))
        now += 24 * 3600
        self.assertIn(MARK, edit("first"))
        stored = (self.data / "test-change/routing-v2.sqlite3").read_bytes()
        for value in (b"worker-1", b"test_app.py", b"assert parse", b"test_empty"):
            self.assertNotIn(value, stored)

    def test_a_changing_edit_gets_the_note_once_per_agent(self):
        text = self.context(self.success(self.pre()))
        self.assertIn(MARK + ": this call changes or removes existing lines of a test file (test_app.py).", text)
        self.assertIn("`Tests changed: <tests> — <why>`", text)
        self.assertIn("`Изменённые тесты:`", text)
        self.assertIn("original failure still shows", text)
        self.assertIn("valid alternative passes", text)
        self.assertNotIn(str(self.work), text)
        self.assertLessEqual(len(text[text.index(MARK):]), 360)
        # The next changing edit of the same agent, whatever its tool, gets nothing.
        self.assertNotIn(MARK, json.dumps(self.success(self.pre(prompt_id="p2"))))
        self.assertNotIn(MARK, json.dumps(self.success(self.pre("Write", {"content": "x = 1\n"}))))
        # Each subagent of the session gets its own note.
        self.assertIn(MARK, self.context(self.success(self.pre(agent_id="a1"))))
        self.assertNotIn(MARK, json.dumps(self.success(self.pre(agent_id="a1"))))
        self.assertIn(MARK, self.context(self.success(self.pre(agent_id="a2"))))
        # Another session starts again.
        self.assertIn(MARK, self.context(self.success(self.pre(session_id="s2"))))

    def test_the_note_names_the_forms_the_skill_asks_for(self):
        skill = (ROOT / "skills" / changed_tests.SKILL / "SKILL.md").read_text(encoding="utf-8")
        labels = re.findall(r"`([^`:]+:)", changed_tests.text("test_app.py"))
        self.assertEqual(["Tests changed:", "Изменённые тесты:"], labels)
        for label in labels:
            self.assertIn(f"`{label} <", skill)

    def test_each_write_tool_that_drops_or_changes_a_line_counts(self):
        cases = {
            "reorder": ("Write", {"content": "\n".join(reversed(OLD.splitlines()))}),
            "partial line": ("Edit", {"old_string": "parse('1')", "new_string": "parse('1')\n    return"}),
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
            self.file(TEST, "x\nx\n" if label == "a repeated line kept once" else OLD)
            with self.subTest(label):
                self.assertIn(MARK, self.context(self.success(self.pre(tool, data, path, session_id=f"s{number}"))))

    def test_a_pure_addition_gets_no_note_and_leaves_the_note_for_a_change(self):
        added = "\n\ndef test_blank():\n    assert parse(' ') is None\n"
        cases = {
            "an anchored addition": ("Edit", {"old_string": "def test_empty():",
                                              "new_string": "def test_spaces():\n    pass\n\n\ndef test_empty():"}),
            "early return insertion": ("Edit", {"old_string": "def test_empty():",
                                               "new_string": "def test_empty():\n    return"}),
            "net addition": ("MultiEdit", {"edits": [
                {"old_string": "def test_parse():", "new_string": "def test_other():"},
                {"old_string": "def test_other():", "new_string": "def test_parse():\n    pass"}]}),
            "blank lines only": ("Edit", {"old_string": "\n\n", "new_string": "\n"}),
            "trailing spaces only": ("Edit", {"old_string": "def test_empty():  ", "new_string": "def test_empty():"}),
            "additions in each edit": ("MultiEdit", {"edits": [
                {"old_string": "def test_parse():", "new_string": "@cases\ndef test_parse():"}]}),
            "a rewrite that keeps every line": ("Write", {"content": OLD + added}),
            "an inserted cell": ("NotebookEdit", {"cell_id": "c1", "edit_mode": "insert", "new_source": "x = 1"}),
        }
        self.file("tests/test_cells.ipynb", "{}")
        for label, (tool, data) in cases.items():
            if label == "trailing spaces only":
                self.file(TEST, OLD.replace("empty():", "empty():  "))
            path = "tests/test_cells.ipynb" if tool == "NotebookEdit" else TEST
            with self.subTest(label):
                self.assertNotIn(MARK, json.dumps(self.success(self.pre(tool, data, path))))
        self.assertIn(MARK, self.context(self.success(self.pre())))

    def test_a_file_created_in_the_session_gets_no_note_for_any_agent(self):
        new = "tests/unit/test_new.py"
        self.assertNotIn(MARK, json.dumps(self.success(self.pre("Write", {"content": OLD}, new, agent_id="a1"))))
        for agent in ("a1", None):
            with self.subTest(agent=agent):
                self.assertNotIn(MARK, json.dumps(self.success(self.pre(path=new, agent_id=agent))))
        # The created file did not use up the note for an existing one.
        self.assertIn(MARK, self.context(self.success(self.pre())))

    def test_a_file_that_is_not_a_test_gets_no_note(self):
        for path in ("src/app.py", "tmp/tests/test_probe.py", "node_modules/pkg/tests/test_x.py",
                     "tests/README.md", "tests/notes.rst", "src/Contest.cs", "tests/../src/ordinary.py"):
            self.file(path, OLD)
            with self.subTest(path=path):
                self.assertNotIn(MARK, json.dumps(self.success(self.pre(path=path))))
        # A fixture under a test directory and an interface test are tests.
        for number, path in enumerate(("tests/fixtures/expected.json", "web/Panel.test.tsx", "src/ParserTests.cs")):
            self.file(path, "{\n  \"a\": 1\n}\n")
            with self.subTest(path=path):
                output = self.success(self.pre(data={"old_string": "\"a\": 1", "new_string": "\"a\": 2"}, path=path,
                                                 session_id=f"f{number}"))
                self.assertIn(MARK, self.context(output))

    def test_the_skill_note_of_the_same_call_is_kept_in_either_form(self):
        event = self.pre()
        text = self.context(self.run_event(event))
        self.assertIn("Assay skill note: this call edits a test file (test_app.py)", text)
        self.assertNotIn(MARK, text)
        self.file(TEST, OLD.replace("== 1", "== 2"))
        self.assertIn(MARK, self.context(self.run_event(self.post(event))))
        self.file(TEST, OLD)
        environment = self.environment(skill_note_form="deny")
        event = self.pre(session_id="s2", transcript_path=failed_read(self.work / "failure.jsonl", "test-writing"))
        output = self.run_event(event, environment)["hookSpecificOutput"]
        self.assertEqual("deny", output["permissionDecision"])
        self.assertNotIn(MARK, output["permissionDecisionReason"])
        self.assertIn("assay:test-writing", output["permissionDecisionReason"])
        self.assertIn(MARK, self.context(self.success(self.pre(session_id="s2"), environment)))

    def test_ui_note_on_the_same_result_survives(self):
        path = "web/Panel.test.tsx"
        self.file(path, "<button>Save</button>")
        event = self.pre(path=path, data={"old_string": "<button>Save</button>", "new_string": "<button>OK</button>"})
        context = self.context(self.success(event, self.environment(ui_edit_review=True)))
        self.assertIn("Open the affected screen", context)
        self.assertIn(MARK, context)

    def test_codex_a_disabled_rule_or_skill_and_no_state_get_nothing(self):
        output, _ = process(self.pre(), "codex", self.environment())
        self.assertNotIn(MARK, json.dumps(output))
        for environment in (self.environment(disabled_rules=[changed_tests.RULE]),
                            self.environment(disabled_skills=["skill/code-change"]), {}):
            with self.subTest(environment=environment):
                self.assertNotIn(MARK, json.dumps(self.success(self.pre(), environment)))
                event = self.pre()
                self.run_event(event)
                self.file(TEST, OLD.replace("== 1", "== 2"))
                self.assertNotIn(MARK, json.dumps(self.run_event(self.post(event), environment)))
                self.file(TEST, OLD)
        for name in ("PostToolUse", "Stop"):
            self.assertNotIn(MARK, json.dumps(self.run_event({**self.pre(), "hook_event_name": name})))
        self.assertNotIn(MARK, json.dumps(self.run_event(self.pre(session_id=""))))
        # The note still comes after all of these.
        self.assertIn(MARK, self.context(self.success(self.pre())))


if __name__ == "__main__":
    unittest.main()
