"""Report checks after code or plan changes, using local events without model runs."""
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
from runtime import activation, reports
from runtime.cli import process
from hook_material import material

APP = "C:\\work\\src\\parser.py"
TESTS = "C:\\work\\tests\\test_parser.py"
PAGE = "C:\\work\\web\\Panel.vue"
PLAN = "C:\\work\\docs\\plans\\2026-10-ingest.md"
CREATED = "File created successfully at: {}"
UPDATED = "The file {} has been updated successfully."


def tool(name, data, ident):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": ident, "name": name, "input": data}]}}


def returned(ident, text="ok"):
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": ident, "content": text}]}}


def edit(path, ident="e1", text="b", *, old="a"):
    return [tool("Edit", {"file_path": path, "old_string": old, "new_string": text}, ident),
            returned(ident, UPDATED.format(path))]


def write(path, ident="w1", text="x = 1\n", new=True):
    return [tool("Write", {"file_path": path, "content": text}, ident),
            returned(ident, (CREATED if new else UPDATED).format(path))]


def prompt(text="Fix the parser"):
    return {"type": "user", "message": {"role": "user", "content": text}}


def load(skill="assay:implementation-planning", ident="s1"):
    return [tool("Skill", {"skill": skill}, ident), returned(ident, material(skill))]


PLANNING = load()


def said(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


class LineTests(unittest.TestCase):
    def test_intermediate_status_and_short_dividers_keep_the_checks_table_open(self):
        for divider in ("--- | --- | ---", "- | - | -"):
            for other in ("", "Pending | build | running\n"):
                with self.subTest(divider=divider, other=other):
                    start = "Status | Check | Result\n" + divider + "\nVerified | unit | passed\n" + other
                    missing = start + "Verified | smoke | |"
                    self.assertTrue(reports.incomplete_verification(missing))
                    self.assertFalse(reports.has_verification(missing))
                    self.assertTrue(reports.has_verification(start + "Verified | smoke | passed"))
                    self.assertFalse(reports.incomplete_verification(start + "\nVerified | smoke | |"))

    def test_optional_review_needs_a_visibly_unfinished_table(self):
        table = "| Статус | Проверка | Итог |\n| :--- | --- | ---: |"
        for tail in ("", "\nПроверено | тесты", "\n| Проверено | unit | ok |\n| Проверено | smoke | |"):
            self.assertTrue(reports.incomplete_verification(table + tail))
        for text in ("OK", "Verified | unit", "Status | Check | Result", "~~~\n" + table + "\n~~~",
                     table + "\n| Не проверено | CI | ошибка |", table + "\n| Передано | CI | релиз |",
                     table + "\n| Проверено | unit | ok |\n\nVerified | example"):
            self.assertFalse(reports.incomplete_verification(text))

    def test_labels_count_at_a_line_start_in_either_language_and_form(self):
        for text in ("Verified: unit suite — local venv — after the parser fix", "- Not verified: Linux — no runner",
                     "**Проверено:** тесты — локально — после правки", "* **Не проверено**: CI", "  __Verified__: x"):
            with self.subTest(text=text):
                self.assertTrue(reports.has_verification("Done.\n" + text))
        for text in ("I verified: the parser", "Unverified: x", "Verified that it works", "Проверено вручную"):
            with self.subTest(text=text):
                self.assertFalse(reports.has_verification(text))
        for heading in ("## What already exists", "### 2. Что уже есть", "# What already exists in the project"):
            with self.subTest(heading=heading):
                self.assertTrue(reports.has_existing("# Plan\n\n" + heading + "\n- x"))
        self.assertFalse(reports.has_existing("What already exists: nothing"))

    def test_a_table_row_counts_only_with_a_label_in_its_first_cell(self):
        for row in ("| Проверено | тесты | 33 из 33 |", "| Не проверено | CI | нет доступа |",
                    "| Verified | unit suite | passes |", "| **Not verified** | Linux | no runner |"):
            with self.subTest(row=row):
                self.assertTrue(reports.has_verification("Done.\n\n" + row))
        for row in ("| Статус | Проверка | Итог |", "| --- | --- | --- |", "| Проверено вручную | x |",
                    "| Тесты | Проверено |", "Проверено | тесты"):
            with self.subTest(row=row):
                self.assertFalse(reports.has_verification(row))

    def test_chinese_labels_count_as_a_line_a_table_row_and_a_heading(self):
        for text in ("已验证：单元测试 — 本地 — 解析器修复之后", "- 未验证: Linux — 没有运行器", "**已验证**：测试",
                     "| 已验证 | 单元测试 | 通过 |", "| **未验证** | CI | 无权限 |"):
            with self.subTest(text=text):
                self.assertTrue(reports.has_verification("完成。\n\n" + text))
        # The header row and a status word inside a sentence or a later cell are no report line.
        for text in ("| 状态 | 检查 | 结果 |", "我已验证：解析器", "| 测试 | 已验证 |", "已验证了解析器"):
            with self.subTest(text=text):
                self.assertFalse(reports.has_verification(text))
        # A Chinese heading can go on without a space, as an English one does after one.
        for heading in ("## 已有什么", "### 2. 已有什么", "## 已有什么与取舍"):
            with self.subTest(heading=heading):
                self.assertTrue(reports.has_existing("# 计划\n\n" + heading + "\n- x"))
        self.assertFalse(reports.has_existing("已有什么：无"))

    def test_the_skills_name_the_forms_the_check_reads_and_no_others(self):
        def passage(skill, marker):
            """The skill's text from the marker to the end of the clause that names the English fallback."""
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            found = re.findall(re.escape(marker) + r".*?any other language[^.;:)]*", text, re.S)
            self.assertEqual(1, len(found), (skill, marker))
            return found[0]

        def localized(text):
            """The forms in code spans that are not ASCII, a table header split into its column names."""
            spans = re.findall(r"`([^`\n]+)`", text)
            return {name.strip() for span in spans for name in span.split("|") if not name.strip().isascii()}

        report = passage("code-change", "Write the labels and column names")
        plan = passage("implementation-planning", "section headed `What already exists`")
        table = ("Status", "Check", "Result", "Verified", "Not verified")
        self.assertEqual({form for label in table for form in reports.LABELS[label]}, localized(report))
        self.assertEqual(set(reports.LABELS["What already exists"]), localized(plan))
        for text in (report, plan):
            for language in reports.LANGUAGES:
                self.assertIn(language, text)
            self.assertIn("English", text)
        self.assertEqual(set(reports.LABELS), {*table, "What already exists"})
        # Each form is in the language the table puts it under, so a swapped pair fails.
        for russian, chinese in reports.LABELS.values():
            self.assertRegex(russian, r"^[А-Яа-яЁё ]+$")
            self.assertRegex(chinese, r"^[\u4e00-\u9fff]+$")

    def test_the_activation_list_matches_the_module(self):
        self.assertEqual(reports.RULES, activation.REPORT_RULES)
        self.assertEqual(frozenset(reports.RULES), activation.load_rules(ROOT)[0].report_rules)
        catalog = {rule["skill"].split("/", 1)[1] for rule in activation.load_rules(ROOT)[0]}
        self.assertLessEqual({row.skill for row in reports.ROWS}, catalog)

    def test_a_setting_that_disables_the_removed_reuse_row_still_loads_and_changes_nothing(self):
        self.assertNotIn("report-reuse", reports.RULES)
        self.assertEqual(activation.load_rules(ROOT), activation.load_rules(ROOT, disabled_rules=["report-reuse"]))


class StopTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def transcript(self, *entries, name="session.jsonl"):
        path = self.directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        flat = [item for entry in entries for item in (entry if isinstance(entry, list) else [entry])]
        path.write_text("".join(json.dumps(entry) + "\n" for entry in flat), encoding="utf-8")
        return str(path)

    def stop(self, *entries, last="Done.", **extra):
        return {"session_id": "s1", "hook_event_name": "Stop", "transcript_path": self.transcript(*entries),
                "last_assistant_message": last, **extra}

    def note(self, event, rules=reports.RULES, skills=None):
        result = reports.stopped(event, rules, skills)
        return result["hookSpecificOutput"]["additionalContext"] if result else ""

    def test_edited_code_without_a_verification_line_is_named(self):
        for path in (APP, TESTS, PAGE):
            with self.subTest(path=path):
                text = self.note(self.stop(prompt(), edit(path)))
                self.assertIn("this turn edited " + path.split("\\")[-1], text)
                self.assertIn("a table `Status | Check | Result`", text)
                self.assertIn("labels in the reply's language if it is Russian or Chinese, otherwise in English", text)
                # Cost counts in minutes of the role's level: a whole suite is one call, not a cheap check.
                self.assertIn("a check of your role's level that finishes within minutes is run now", text)
                self.assertNotIn("a call or two", text)
                self.assertIn("tried and failed, with the error", text)
                self.assertIn("what will settle it and the record that tracks it", text)
                self.assertIn("without explaining it", text)
                # A literal English line in the note is what a Russian reply copied.
                self.assertNotIn("`Verified:", text)
                self.assertNotIn("C:\\work", text)
        text = self.note(self.stop(prompt(), edit(APP), edit(TESTS, "e2"), edit(APP, "e3")))
        self.assertIn("edited parser.py, test_parser.py and", text)

    def test_a_shell_edit_is_seen_through_the_files_the_turn_stages(self):
        shell = ("cd web && python - <<'EOF'\nopen('static/styles.css','w').write('x')\nEOF\n; "
                 "git add web/static/styles.css docs/notes.md; git commit -q -m 'fix(web): x'")
        text = self.note(self.stop(prompt(), tool("Bash", {"command": shell}, "b1"), returned("b1")))
        self.assertIn("this turn edited styles.css and", text)
        for command in ("git add docs/guide.md README.md", "git -C repo add -A src tests", "git status src/app.py",
                        "echo git add src/app.py.bak"):
            with self.subTest(command=command):
                self.assertEqual("", self.note(self.stop(prompt(), tool("PowerShell", {"command": command}, "b1"),
                                                         returned("b1"))))
        self.assertIn("app.py", self.note(self.stop(prompt(), tool("PowerShell", {
            "command": "git -C C:/work add -A src/app.py; git -C C:/work commit -m x"}, "b1"), returned("b1"))))

    def test_a_verification_line_or_no_code_edit_keeps_it_silent(self):
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), last="Fixed.\nVerified: suite — venv — after fix")))
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), last="Не проверено: CI — нет доступа")))
        table = "Fixed.\n\n| Статус | Проверка | Итог |\n| --- | --- | --- |\n| Проверено | тесты | проходят |"
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), last=table)))
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), last="| Статус | Итог |\n| --- | --- |")))
        for path in ("C:\\work\\docs\\guide.md", "C:\\work\\tmp\\probe.py", "C:\\work\\config.yaml",
                     "C:\\work\\.private\\x\\parse.py"):
            with self.subTest(path=path):
                self.assertEqual("", self.note(self.stop(prompt(), edit(path))))
        self.assertEqual("", self.note(self.stop(prompt(), tool("Read", {"file_path": APP}, "r1"), returned("r1"))))

    def test_only_filled_fields_outside_examples_report_an_edit(self):
        for text in ("Verified:", "- **Не проверено:**  ", "已验证：\t\nDone.", "**Verified**:  ",
                     "| Verified | | passed |", "未验证 | CI | ", "| Не проверено | CI |  |",
                     "Verified | ** ** | passed", "```\nVerified:\n```",
                     "| Verified | a \\| b |", "    Verified: example", "\t已验证：示例",
                     "```text\nVerified: suite\n```", "  ~~~\n| Проверено | CI | ok |\n  ~~~",
                     "````md\n```\n~~~\n已验证：示例\n````", "~~~\nVerified: suite"):
            with self.subTest(text=text):
                self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), said(text), last=text)))
        for text in ("Status | Check | Result\n--- | --- | ---\nVerified | suite | passed",
                     "**Не проверено** | CI | нет доступа |", "未验证 | CI | 无权限",
                     "~~~md\r\nVerified:\r\n~~~~\r\n- **已验证：** `pytest`", "1. Verified: suite"):
            with self.subTest(text=text):
                self.assertEqual("", self.note(self.stop(prompt(), edit(APP), last=text)))
                self.assertEqual("", self.note(self.stop(prompt(), edit(APP), said(text))))

    def test_plan_headings_inside_code_do_not_count(self):
        example = "```md\n## What already exists\n- example\n```"
        self.assertIn("2026-10-ingest.md", self.note(self.stop(prompt(), PLANNING, write(PLAN, text=example))))
        plan = example + "\n## 已有什么\n- x"
        self.assertEqual("", self.note(self.stop(prompt(), PLANNING, write(PLAN, text=plan))))

    def test_one_complete_row_does_not_cover_an_unfinished_check(self):
        table = "Status | Check | Result\n--- | --- | ---\nVerified | unit | passed\n"
        for row in ("Verified | smoke", "| Verified | smoke | |", "Verified | | passed"):
            with self.subTest(row=row):
                text = table + row
                self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), said(text), last=text)))
        for row in ("Not verified | smoke | failed to connect", "Not verified | smoke | handed to release"):
            self.assertEqual("", self.note(self.stop(prompt(), edit(APP), last=table + row)))

    def test_an_existing_options_heading_needs_a_body_in_the_same_section(self):
        for heading in ("## What already exists", "## Что уже есть", "## 已有什么"):
            with self.subTest(heading=heading):
                plan = "# Plan\n" + heading + "\n\n## Steps\n- Import"
                self.assertFalse(reports.has_existing(plan.replace("## Steps", "### Library\n## Steps")))
                self.assertIn("2026-10-ingest.md", self.note(self.stop(prompt(), PLANNING, write(PLAN, text=plan))))
                revised = plan.replace("## Steps", "### Library\nBuilt in\n## Steps")
                self.assertEqual("", self.note(self.stop(prompt(), PLANNING, write(PLAN, text=revised))))
        long_plan = "# Plan\n" + "x" * reports.MAX_TEXT + "\n## What already exists\n- Library"
        self.assertEqual("", self.note(self.stop(prompt(), PLANNING, write(PLAN, text=long_plan))))

    def test_only_this_turn_counts(self):
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), prompt("Thanks, now explain"))))
        compacted = [{"type": "system", "subtype": "compact_boundary"},
                     {"type": "user", "isCompactSummary": True, "message": {"role": "user", "content": "Summary"}}]
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), *compacted)))
        # A task notification starts a turn too; edits before it belong to the earlier one.
        notification = {"type": "user", "message": {"role": "user", "content": "<task-notification> done"}}
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), notification)))

    def test_the_report_waits_for_a_background_task_of_the_turn(self):
        def finished(*names):
            tags = "".join(f"<task-id>{name}</task-id>\n" for name in names)
            return {"type": "user", "message": {"role": "user", "content": f"<task-notification>\n{tags}<status>completed</status>"}}
        command = [tool("Bash", {"command": "gate", "run_in_background": True}, "b1"),
                   returned("b1", "Command running in background with ID: task1. Output is being written to: x")]
        agent = [tool("Agent", {"description": "build: parser — fix the error message"}, "a1"),
                 returned("a1", "Async agent launched successfully. (Internal metadata.) agentId: worker1 (internal ID)")]
        # Still running: the final message is still to come.
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), command, last="The gate runs in the background.")))
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), agent, last="The worker is running.")))
        # Finished: the edit before the notification is asked for, so the wait loses nothing.
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), command, finished("task1"))))
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), agent, finished("worker1"))))
        by_call = {"type": "user", "message": {"role": "user", "content": "<task-notification>\n<tool-use-id>b1</tool-use-id>"}}
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), command, by_call)))
        queued = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "<task-notification><task-id>task1</task-id>"}}
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), command, queued)))
        # One of two still running keeps it waiting; a report after the wait settles it.
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), command, agent, finished("task1"), last="One to go.")))
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), command, finished("task1"), last="Verified: gate — passed")))

    def test_only_the_recipient_can_suspend_or_end_its_report_check(self):
        launch = tool("Bash", {"run_in_background": True, "command": "build"}, "b1")
        for other in ({"agentId": "other"}, {"sessionId": "other"}, {"isSidechain": True}, {"cwd": "other"}):
            with self.subTest(other=other):
                event = self.stop(prompt(), edit(APP), {**launch, **other})
                self.assertIn("parser.py", self.note(event))
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), {**prompt(), "agentId": "other"})))
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), launch)))

    def test_a_command_the_client_moved_to_the_background_makes_the_report_wait(self):
        moved = [tool("Bash", {"command": "gate"}, "b1"),
                 returned("b1", "ok\nCommand was moved to the background (ID: bmv7q2k1x) after running for 180s. "
                                "Output is being written to: x")]
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), moved, last="The gate runs in the background.")))
        done = {"type": "user", "message": {"role": "user", "content": "<task-notification><task-id>bmv7q2k1x</task-id>"}}
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), moved, done)))

    def test_only_a_running_launch_of_this_turn_makes_the_report_wait(self):
        command = [tool("Bash", {"command": "gate", "run_in_background": True}, "b1"),
                   returned("b1", "Command running in background with ID: task1.")]
        refused = [tool("Bash", {"command": "gate", "run_in_background": True}, "b1"),
                   {"type": "user", "message": {"role": "user", "content": [
                       {"type": "tool_result", "tool_use_id": "b1", "is_error": True, "content": "not run"}]}}]
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), refused)))
        self.assertIn("parser.py", self.note(self.stop(prompt("first"), command, prompt(), edit(APP))))
        # The check itself asks a subagent at once; the runtime skips a subagent's wait before it runs.
        event = {"session_id": "s1", "hook_event_name": "SubagentStop", "agent_id": "w1", "last_assistant_message": "Done.",
                 "agent_transcript_path": self.transcript(prompt("packet"), edit(APP), command)}
        self.assertIn("parser.py", self.note(event))
        # A plan is asked for whatever runs in the background.
        self.assertIn("2026-10-ingest.md", self.note(self.stop(prompt(), PLANNING, write(PLAN, text="# Plan"), command)))
        # A relayed message before any launch still starts a turn.
        other = {"type": "user", "message": {"role": "user", "content": "<task-notification><task-id>old</task-id>"}}
        done = {"type": "user", "message": {"role": "user", "content": "<task-notification><task-id>task1</task-id>"}}
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), other, command, done)))

    def test_only_a_later_confirmed_stop_ends_a_background_wait(self):
        launched = [tool("Bash", {"run_in_background": True, "command": "build"}, "b1"),
                    returned("b1", "Command running in background with ID: task1.")]
        stop = tool("TaskStop", {"task_id": "task1"}, "s1")
        for entries in ([*launched, stop], [*launched, stop, returned("wrong")],
                        [stop, returned("s1"), *launched], [*launched, said("<task-notification><task-id>task1</task-id>")]):
            with self.subTest(entries=entries):
                self.assertEqual("", self.note(self.stop(prompt(), edit(APP), entries)))
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), launched, stop, returned("s1"))))
        example = [tool("Read", {"file_path": "manual.md"}, "r1"),
                   returned("r1", "Command running in background with ID: example.")]
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), example)))

    def test_an_edit_already_reported_in_the_turn_is_not_asked_for_again(self):
        def said(text):
            return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}
        # Shapes from a live session: a hand-back is a meta user entry, a notification a queued attachment.
        hand_back = {"type": "user", "isMeta": True, "message": {"role": "user", "content": [
            {"type": "text", "text": "Another Claude session sent a message:\n<agent-message from=\"a1\">done"}]}}
        queued = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "<task-notification>x"}}
        reported = said("Fixed.\n- Проверено: suite — venv — after the fix")
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), reported, hand_back, queued, last="Waiting.")))
        # An edit after the report is asked for, and only that one.
        text = self.note(self.stop(prompt(), edit(APP), reported, hand_back, edit(TESTS, "e2"), last="Done."))
        self.assertIn("this turn edited test_parser.py and", text)
        self.assertNotIn("parser.py, ", text)
        # Without a report the edit before the relayed messages is still asked for.
        self.assertIn("parser.py", self.note(self.stop(prompt(), edit(APP), hand_back, queued, last="Waiting.")))
        # A table in an earlier message of the turn reports the edit too.
        tabled = said("| Статус | Проверка | Итог |\n| --- | --- | --- |\n| Проверено | тесты | проходят |")
        self.assertEqual("", self.note(self.stop(prompt(), edit(APP), tabled, hand_back, last="Waiting.")))

    def test_a_new_source_file_asks_only_for_the_verification_line(self):
        # The hook cannot see whether a reuse decision was taken, so a new file adds no reuse demand.
        text = self.note(self.stop(prompt(), write(APP)))
        self.assertIn("this turn edited parser.py", text)
        self.assertNotIn("created", text)
        self.assertNotIn("Reuse", text)
        self.assertEqual("", self.note(self.stop(prompt(), write(APP), last="Verified: suite — after the new parser")))

    def test_a_plan_without_the_existing_section_is_named(self):
        text = self.note(self.stop(prompt("Plan the ingest"), PLANNING, write(PLAN, text="# Plan\n\n## Units\n- U1")))
        self.assertIn("implementation-planning: this turn wrote 2026-10-ingest.md", text)
        self.assertIn("for a plan, add the section to the plan file", text)
        for entries in ([write(PLAN, text="# Plan\n\n## What already exists\n- none\n")],
                        [write(PLAN, text="# План\n\n## 1. Что уже есть\n- ничего\n")],
                        [write(PLAN, text="# Plan\nTODO"), edit(PLAN, "e9", old="TODO", text="## What already exists\n- x\n")],
                        [edit(PLAN)], [write("C:\\work\\docs\\explanation.md", text="# Notes")]):
            with self.subTest(entries=entries):
                self.assertEqual("", self.note(self.stop(prompt("Plan the ingest"), PLANNING, *entries)))
        # A later rewrite without the section brings the note back.
        self.assertIn("2026-10-ingest.md", self.note(self.stop(
            prompt(), PLANNING, write(PLAN, text="## What already exists\n- x"), write(PLAN, "w2", text="# Plan v2"))))

    def test_latest_successful_heading_edit_controls_the_plan_check(self):
        heading = "## What already exists"
        plan = write(PLAN, text="# Plan\n\n" + heading + "\n- renderer")
        removed = edit(PLAN, old=heading, text="## Notes")
        failure = returned("e1")
        failure["message"]["content"][0]["is_error"] = True
        self.assertIn("2026-10-ingest.md", self.note(self.stop(prompt(), PLANNING, plan, removed)))
        for tail in ([removed[0], failure], edit(PLAN, old=heading, text=heading),
                     [*removed, *edit(PLAN, "e2", old="## Notes", text=heading)]):
            with self.subTest(tail=tail):
                self.assertEqual("", self.note(self.stop(prompt(), PLANNING, plan, tail)))

    def test_partial_and_multiple_edits_use_the_resulting_heading(self):
        plan = write(PLAN, text="# Plan\n\n## What already exists\n- renderer")
        first = edit(PLAN, old="exists", text="works")
        self.assertIn("this turn wrote", self.note(self.stop(prompt(), PLANNING, plan, first)))
        restore = tool("MultiEdit", {"file_path": PLAN, "edits": [
            {"old_string": "works", "new_string": "exists"},
            {"old_string": "renderer", "new_string": "parser"}]}, "e2")
        self.assertEqual("", self.note(self.stop(prompt(), PLANNING, plan, first, restore, returned("e2"))))

    def test_a_research_table_is_not_a_plan_even_after_reading_the_planner(self):
        verdicts = "| Finding | Verdict |\n| --- | --- |\n| F1 | holds |\n"
        review = "C:\\work\\tmp\\review\\plans.md"
        # A reviewer with only the audit skill writes its verdicts to a file named like a plan.
        for path in (review, PLAN):
            with self.subTest(path=path):
                self.assertEqual("", self.note(self.stop(
                    prompt("Review the plans"), load("assay:independent-audit"), write(path, text=verdicts))))
        # A researcher can receive the entire skill as the subject of their analysis.
        read = [tool("Read", {"file_path": "C:\\cache\\assay\\skills\\implementation-planning\\SKILL.md"}, "r1"),
                returned("r1", material("implementation-planning"))]
        compacted = [{"type": "system", "subtype": "compact_boundary"},
                     {"type": "attachment", "attachment": {"type": "invoked_skills",
                                                           "skills": [{"name": "implementation-planning",
                                                                       "content": material("implementation-planning")}]}}]
        for entries in ([prompt(), PLANNING], [prompt(), read], [PLANNING, prompt("earlier"), said("Ok."), prompt()],
                        [PLANNING, *compacted, prompt()]):
            with self.subTest(entries=entries):
                for path in (review, "C:\\work\\research\\planning.md", "docs/planning-results.md"):
                    self.assertEqual("", self.note(self.stop(*entries, write(path, text=verdicts))))
                self.assertIn("this turn wrote plans.md",
                              self.note(self.stop(*entries, write(review, text="# Implementation plan\n\n1. Import"))))
        # A load that a compaction did not keep is gone.
        self.assertEqual("", self.note(self.stop(PLANNING, {"type": "system", "subtype": "compact_boundary"}, prompt(),
                                                 write(review, text="# Plan\n"))))

    def test_report_requires_a_successful_call_in_the_same_recipient(self):
        for action in (write(PLAN, text="# Plan"), edit(APP)):
            call, result = action
            failure = json.loads(json.dumps(result))
            failure["message"]["content"][0]["is_error"] = True
            for other in ([], [failure], [{**result, "agentId": "other"}], [returned("other")],
                          [result, failure], [{**result, "sessionId": "other"}]):
                with self.subTest(call=call, other=other):
                    self.assertEqual("", self.note(self.stop(prompt(), PLANNING, call, *other)))
            self.assertTrue(self.note(self.stop(prompt(), PLANNING, call, failure, call, result)))

    def test_a_failed_edit_does_not_add_the_missing_plan_section(self):
        call, failure = edit(PLAN, text="## What already exists\nRenderer")
        failure["message"]["content"][0]["is_error"] = True
        self.assertIn("this turn wrote", self.note(self.stop(prompt(), PLANNING, write(PLAN), call, failure)))

    def test_all_missing_lines_come_in_one_note(self):
        text = self.note(self.stop(prompt(), PLANNING, write(APP), write(PLAN, "w2", text="# Plan")))
        self.assertTrue(text.startswith("Assay report check:"))
        self.assertEqual(2, text.count("\n- "))

    def test_rules_skills_a_second_stop_and_a_subagent(self):
        event = self.stop(prompt(), write(APP))
        self.assertEqual("", self.note(event, rules=("plan-existing",)))
        self.assertIn("edited parser.py", self.note(event, rules=("report-verification",)))
        self.assertEqual("", self.note(event, skills={"implementation-planning"}))
        self.assertEqual("", self.note({**event, "stop_hook_active": True}))
        self.assertEqual("", self.note({**event, "last_assistant_message": None}))
        self.assertEqual("", self.note({**event, "transcript_path": str(self.directory / "missing.jsonl")}))
        worker = [{**entry, "isSidechain": True} for entry in [prompt("Packet"), *edit(APP)]]
        sub = {"session_id": "s1", "hook_event_name": "SubagentStop", "agent_id": "a1", "last_assistant_message": "Done.",
               "agent_transcript_path": self.transcript(*worker, name="agent-a1.jsonl")}
        self.assertIn("this subagent", self.note(sub))
        self.assertEqual("", self.note({**sub, "agent_id": None}))
        # The root agent does not count a worker's edits that appear in its own file as sidechain entries.
        self.assertEqual("", self.note(self.stop(prompt(), *worker)))

    def test_codex_review_waits_for_a_tracked_call_and_ignores_a_rejected_edit(self):
        config = self.directory / "hooks.json"
        config.write_text(json.dumps({"codex_report_review": True}), encoding="utf-8")
        env = {"ASSAY_HOOK_CONFIG": str(config), "PLUGIN_DATA": str(self.directory)}

        def send(name, **fields):
            event = dict(session_id="test", turn_id="first", cwd=str(Path(ROOT.anchor) / "sample"),
                         transcript_path="unused", hook_event_name=name, **fields)
            reply, error = process(event, "codex", env)
            self.assertIsNone(error)
            return reply

        stop = dict(stop_hook_active=False, last_assistant_message="Status | Check | Result\n--- | --- | ---")
        patch = dict(tool_name="apply_patch", tool_input={
            "command": "*** Begin Patch\n*** Add File: src/a.py\n+x = 1\n*** End Patch"})
        send("PreToolUse", tool_use_id="failed", **patch)
        send("PostToolUse", tool_use_id="failed", tool_response="Error: rejected", **patch)
        self.assertEqual({}, send("Stop", **stop))
        send("PreToolUse", tool_use_id="saved", **patch)
        send("PostToolUse", tool_use_id="saved", tool_response="Success. Updated the following files:\nA src/a.py\n",
             **patch)
        check = dict(tool_name="Bash", tool_use_id="suite", tool_input={"command": "python -m pytest tests/test_a.py"})
        send("PreToolUse", **check)
        send("PostToolUse", tool_response={"running": True, "session_id": 45}, **check)
        self.assertEqual({}, send("Stop", **stop))
        send("PostToolUse", tool_response={"exit_code": 1}, **check)
        self.assertEqual({}, send("Stop", stop_hook_active=False, last_assistant_message="Not verified: pytest failed"))
        self.assertEqual("block", send("Stop", **stop)["decision"])
        self.assertEqual({}, send("Stop", **stop))

    def test_the_runtime_returns_the_note_and_the_rule_turns_it_off(self):
        data = self.directory / "data"
        event = self.stop(prompt(), edit(APP))
        result, error = process(event, "claude", {"CLAUDE_PLUGIN_DATA": str(data)})
        self.assertIsNone(error)
        self.assertIn("Assay report check", result["hookSpecificOutput"]["additionalContext"])
        config = self.directory / "hooks.json"
        config.write_text(json.dumps({"disabled_rules": ["report-verification"], "state_dir": str(data)}), encoding="utf-8")
        self.assertEqual(({}, None), process(event, "claude", {"ASSAY_HOOK_CONFIG": str(config)}))
        # A configuration written for the removed reuse row keeps working and keeps the verification row.
        config.write_text(json.dumps({"disabled_rules": ["report-reuse"], "state_dir": str(data)}), encoding="utf-8")
        result, error = process(event, "claude", {"ASSAY_HOOK_CONFIG": str(config)})
        self.assertIsNone(error)
        self.assertIn("Assay report check", result["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn("report check", json.dumps(process(event, "codex", {"CLAUDE_PLUGIN_DATA": str(data)})[0]))


if __name__ == "__main__":
    unittest.main()
