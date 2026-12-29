"""Replay both sides of local calls. These cases prove handler output, not host delivery."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import cli, receipts
from route_evidence.pipeline_store import PipelineStore

TEST = "web/tests/browser/menu.spec.ts"
EDIT = "@@\n-await expect(menu).toBeFocused()\n+await expect(menu).toBeVisible()"
CODE = "src/model.py"
RUN = "python -m pytest tests/test_flow.py -k retained"
PROJECT = Path(ROOT.anchor) / "sample"
WEB = "mcp__codex_apps__search_service_web_run"
QUERY = {"system2_search_query": [{"q": "private-query"}]}
PAGE = {"open": [{"ref_id": "https://private.example"}]}


def web_result(text="private-page", **fields):
    return {"content": [{"type": "text", "text": text}], **fields}


def delta(path=TEST, content=EDIT, action="Update"):
    body = "\n" + content if content else ""
    return {"command": f"*** Begin Patch\n*** {action} File: {path}{body}\n*** End Patch"}


def saved(path=TEST, status="M"):
    return f"Success. Updated the following files:\n{status} {path}\n"


class CodexGuidance(unittest.TestCase):
    def setUp(self):
        scope = tempfile.TemporaryDirectory()
        self.addCleanup(scope.cleanup)
        self.directory = Path(scope.name)
        self.env = {"PLUGIN_DATA": scope.name}
        # The store is disposable. The mocked product paths must be outside scratch.
        self.actor = dict(session_id="parent", cwd=str(PROJECT), transcript_path="not-for-reading", turn_id="first")
        self.sequence = 0

    def options(self, **values):
        path = self.directory / "options.json"
        path.write_text(json.dumps(values), encoding="utf-8")
        self.env["ASSAY_HOOK_CONFIG"] = str(path)

    def send(self, name, **fields):
        event = {**self.actor, "hook_event_name": name, **fields}
        reply, error = cli.process(event, "codex", self.env)
        self.assertIsNone(error)
        return reply

    def call(self, tool, data, result, **extra):
        self.sequence += 1
        args = dict(tool_name=tool, tool_input=data, tool_use_id=str(self.sequence))
        args.update(extra)
        before = self.send("PreToolUse", **args)
        after = self.send("PostToolUse", tool_response=result, **args)
        for response in (before, after):
            if response:
                self.assertEqual(set(response["hookSpecificOutput"]), {"hookEventName", "additionalContext"})
        return tuple(self.note(x) for x in (before, after))

    @staticmethod
    def note(reply):
        return reply.get("hookSpecificOutput", {}).get("additionalContext", "")

    def shell(self, command, status=0, output="", **extra):
        return self.call("Bash", {"command": command}, {"exit_code": status, "stdout": output}, **extra)

    def edit(self, *args, **kwargs):
        return self.call("apply_patch", *args, **kwargs)

    def test_change_needs_a_full_matched_completion_and_the_original_effect_can_still_be_lost(self):
        data = delta()
        before, after = self.edit(data, "Error: no match")
        self.assertIn("boundary-choices.md", before)
        self.assertEqual("", after)
        before, after = self.edit(data, saved())
        self.assertIn("boundary-choices.md", before)
        self.assertIn("Tests changed:", after)
        self.assertIn("original failure still shows", after)
        self.assertIn("valid alternative passes", after)
        self.assertNotIn("weaken", after)
        again = self.edit(data, saved())
        self.assertNotIn("Tests changed:", again[1])
        self.assertEqual("", again[0])

    def test_new_and_augmented_tests_need_a_boundary_without_a_change_claim(self):
        before, after = self.edit(delta(TEST, "+await page.goto('/')", "Add"), saved(status="A"))
        self.assertIn("boundary-choices.md", before)
        self.assertNotIn("Tests changed:", after)
        self.assertNotIn("Tests changed:", self.edit(delta(), saved())[1])
        other = "tests/test_more.py"
        self.assertNotIn("Tests changed:", self.edit(delta(other, "@@\n+assert done"), saved(other))[1])
        self.assertIn("Tests changed:", self.edit(delta(other, "@@\n-# protected\n+# clarified"), saved(other))[1])

    def test_delete_counts_but_error_top_level_or_unknown_receipt_does_not(self):
        for details in (dict(error="cancelled"), dict(is_error=True), dict(success=False), dict(cancelled=True),
                        dict(running=True), dict(status="aborted"), dict(timedOut=True), dict(is_interrupt=True)):
            self.assertNotIn("Tests changed:", self.edit(delta(), saved(), **details)[1])
        self.assertNotIn("Tests changed:", self.edit(delta(), saved("other.py"))[1])
        self.assertIn("Tests changed:", self.edit(delta(TEST, "", "Delete"), saved(status="D"))[1])

    def test_different_calls_actors_turns_and_projects_do_not_complete_one_another(self):
        variants = [dict(agent_id="a"), dict(transcript_path="else"), dict(cwd="/other"), dict(turn_id="b"),
                    dict(tool_use_id="else"), dict(session_id="else"), dict(tool_input=delta("tests/other.py"))]
        for i, changes in enumerate(variants):
            args = dict(tool_name="apply_patch", tool_input=delta(), tool_use_id=f"call-{i}")
            self.send("PreToolUse", **args)
            post = {**args, **changes}
            output = saved("tests/other.py") if "tool_input" in changes else saved()
            self.assertEqual({}, self.send("PostToolUse", tool_response=output, **post))
        self.assertIn("Tests changed:", self.edit(delta(), saved())[1])
        self.assertIn("Tests changed:", self.edit(delta(), saved(), agent_id="other")[1])

    def test_missing_identity_unknown_calls_and_an_unavailable_store(self):
        for details in (dict(turn_id=None), dict(transcript_path=None), dict(session_id=None),
                        dict(tool_use_id=""), dict(agent_id=[])):
            self.assertEqual(("", ""), self.edit(delta(), saved(), **details))
        self.assertEqual(("", ""), self.edit({"command": "not a patch"}, saved()))
        self.env = {}
        self.assertEqual(("", ""), self.edit(delta(), saved()))

    def test_conflicting_pre_and_out_of_turn_replays_are_not_new_work(self):
        args = dict(tool_name="apply_patch", tool_input=delta(), tool_use_id="edit")
        self.assertIn("boundary-choices", self.note(self.send("PreToolUse", **args)))
        self.send("PreToolUse", **{**args, "tool_input": delta("tests/other.py")})
        self.assertEqual({}, self.send("PostToolUse", tool_response=saved(), **args))
        self.send("PreToolUse", **{**args, "agent_type": "worker", "tool_use_id": "role"})
        self.assertEqual({}, self.send("PostToolUse", **{**args, "agent_type": "editor", "tool_use_id": "role"},
                                       tool_response=saved()))
        self.shell(RUN)
        old = dict(tool_name="Bash", tool_input={"command": RUN}, tool_use_id="1")
        self.send("UserPromptSubmit", turn_id="next", prompt="Proceed")
        self.send("PreToolUse", **args, turn_id="next")
        self.assertEqual({}, self.send("PreToolUse", **old))
        self.assertIn("Tests changed:", self.note(self.send("PostToolUse", **args, turn_id="next",
                                                          tool_response=saved())))

    def test_a_late_first_tool_cannot_displace_the_next_request(self):
        for observed in (False, True):
            with self.subTest(observed=observed):
                self.actor["session_id"] = f"session-{observed}"
                if observed:
                    self.send("UserPromptSubmit", prompt="Look")
                self.send("UserPromptSubmit", prompt="Edit", turn_id="second")
                active = dict(tool_name="apply_patch", tool_input=delta(), tool_use_id="edit", turn_id="second")
                self.send("PreToolUse", **active)
                self.shell(RUN)
                self.assertIn("Tests changed:", self.note(self.send("PostToolUse", **active, tool_response=saved())))
                self.assertEqual("", self.edit(delta(), saved(), turn_id="second")[0])
                self.assertIn("effective-quality-checks.md",
                              self.edit(delta("pytest.ini"), saved("pytest.ini"), turn_id="second")[0])

    def test_unprompted_turns_after_stop_do_not_reuse_previous_material(self):
        self.send("UserPromptSubmit", prompt="Edit")
        ref = "boundary-choices.md"
        self.shell("cat skills/test-writing/references/" + ref, output=receipts.source("test-writing", ref))
        self.send("Stop", last_assistant_message="Done", stop_hook_active=False)
        for turn in ("next", "later"):
            self.assertIn(ref, self.edit(delta(), saved(), turn_id=turn)[0])
            self.assertEqual("", self.edit(delta(), saved(), turn_id=turn)[0])

    def test_old_call_replayed_after_compaction_cannot_restore_a_read(self):
        ref = "boundary-choices.md"
        command = "cat skills/test-writing/references/" + ref
        read = dict(output=receipts.source("test-writing", ref), tool_use_id="old")
        self.shell(command, **read)
        for event in ("PostCompact", "SessionStart"):
            self.send(event, source="resume")
            self.shell(command, **read)
            self.assertIn(ref, self.edit(delta(), saved())[0])
        self.send("PostCompact")
        self.shell(command, output=read["output"], tool_use_id="current")
        self.assertNotIn(ref, self.edit(delta(), saved())[0])

    def test_a_definite_intermediate_result_waits_for_the_matching_final_only(self):
        ref = "boundary-choices.md"
        args = dict(tool_name="Bash", tool_input={"command": "cat skills/test-writing/references/" + ref})
        final = dict(exit_code=0, stdout=receipts.source("test-writing", ref))
        for index, (interim, match) in enumerate((
                ({"running": True, "session_id": 9}, True), ({"status": "pending"}, True),
                ({"running": True, "interrupted": True}, False), ({"status": "aborted"}, False),
                ({"running": True, "error": "failed"}, False))):
            self.actor["turn_id"] = str(index)
            args["tool_use_id"] = str(index) + "b"
            self.send("PreToolUse", **args)
            self.send("PostToolUse", **args, tool_response=interim)
            self.send("PostToolUse", **args, tool_response=final)
            self.assertEqual(match, ref not in self.edit(delta(), saved())[0], interim)

    def test_switch_and_rollback_in_one_turn_cannot_restore_old_confirmations_or_ignore_new_work(self):
        self.shell("cat skills/test-writing/references/boundary-choices.md",
                   output=receipts.source("test-writing", "boundary-choices.md"))
        self.options(disabled_rules=["report-form"])
        self.assertIn("boundary-choices.md", self.edit(delta(), saved())[0])
        self.options(disabled_rules=[])
        self.assertIn("boundary-choices.md", self.edit(delta(), saved())[0])

    def test_aborted_ui_edit_cannot_trigger_a_later_warning(self):
        self.options(ui_edit_review=True)
        path = "web/queue.tsx"
        _, after = self.edit(delta(path, "@@\n-<button>Open</button>\n+<button>Show</button>"), saved(path),
                             cancelled=True)
        self.assertEqual("", after)
        self.assertEqual({}, self.send("Stop", last_assistant_message="Done", stop_hook_active=False))

    def test_full_inner_output_may_quiet_a_hint_but_is_never_certified_as_delivery(self):
        skill = "test-writing"
        ref = "boundary-choices.md"
        command = f"cat skills/{skill}/SKILL.md skills/{skill}/references/{ref}"
        both = receipts.source(skill) + "\n" + receipts.source(skill, ref)
        self.shell(command, output=both)
        before, after = self.edit(delta(), saved())
        self.assertNotIn(ref, before)
        self.assertNotIn("loaded", before + after)
        self.assertIn("Tests changed:", after)
        self.assertIn(ref, self.edit(delta(), saved(), agent_id="second")[0])
        self.assertIn(ref, self.edit(delta(), saved(), turn_id="new")[0])

    def test_changed_material_after_matching_cannot_hide_a_branch(self):
        ref = "boundary-choices.md"
        body = receipts.source("test-writing", ref)
        with patch.object(receipts, "source", side_effect=[body, "replacement", "replacement"]):
            self.shell("cat skills/test-writing/references/" + ref, output=body)
            self.assertIn(ref, self.edit(delta(), saved())[0])

    def test_incomplete_stale_and_path_only_results_are_not_a_match(self):
        name = "test-writing"
        cmd = "cat skills/test-writing/SKILL.md"
        body = receipts.source(name)
        for index, (status, output) in enumerate(((0, cmd), (1, body), (0, body[:-60]), (0, body[60:]))):
            self.actor["turn_id"] = str(index)
            self.shell(cmd, status, output)
            path = "tests/test_unit.py"
            self.assertIn(name, self.edit(delta(path, "@@\n-x\n+y"), saved(path))[0])

    def test_duplicate_and_reordered_results_do_not_count_as_calls(self):
        args = dict(tool_name="Bash", tool_input={"command": RUN}, tool_use_id="run")
        result = dict(exit_code=1, output="failure")
        self.send("PostToolUse", tool_response=result, **args)
        for _ in range(6):
            self.send("PreToolUse", **args)
            self.send("PostToolUse", tool_response=result, **args)
        for _ in range(4):
            self.assertNotIn("rerun note", self.shell(RUN, 1)[0])
        self.assertIn("rerun note", self.shell(RUN)[0])
        self.assertNotIn("rerun note", self.shell(RUN)[0])

    def test_reruns_separate_parameters_and_reset_only_on_changes_to_the_input(self):
        for _ in range(4):
            self.shell(RUN, 1)
        self.assertNotIn("rerun note", self.shell(RUN.replace("retained", "other"))[0])
        self.edit(delta("tests/test_flow.py"), "failure")
        self.edit(delta("tests/test_other.py"), saved("tests/test_other.py"))
        self.assertIn("rerun note", self.shell(RUN)[0])
        self.edit(delta("tests/test_flow.py"), saved("tests/test_flow.py"))
        for _ in range(4):
            self.assertNotIn("rerun note", self.shell(RUN, 1)[0])
        self.assertIn("rerun note", self.shell(RUN)[0])

    def test_plain_native_results_support_only_an_attempt_note(self):
        data = {"command": RUN}
        for result in ("CALIBRATION\r\n", "CALIBRATION\r\n", "Failure\n", "passed\n"):
            self.assertEqual(("", ""), self.call("Bash", data, result))
        before, _ = self.call("Bash", data, "CALIBRATION")
        self.assertIn("rerun note", before)
        self.assertIn("attempt", before)
        self.assertIn("status", before)
        self.assertNotIn("is run", before)
        self.assertEqual(("", ""), self.call("Bash", data, "Success"))

    def test_plain_download_quiets_only_its_own_repeat_until_failure(self):
        data = {"command": "curl https://docs.python.org/3/"}
        self.assertIn("source check", self.call("Bash", data, "body")[0])
        for _ in range(2):
            self.assertNotIn("source check", self.call("Bash", data, "body")[0])
        other = {"command": data["command"] + "library/"}
        self.assertIn("source check", self.call("Bash", other, "body")[0])
        self.assertNotIn("source check", self.shell(data["command"], status=1)[0])
        self.assertIn("source check", self.call("Bash", data, "body")[0])
        self.assertNotIn("source check", self.call("Bash", other, "body")[0])
        self.assertIn("source check", self.call("Bash", data, "body", turn_id="next")[0])

    def test_web_reports_only_the_visible_kind_of_evidence_once(self):
        complete = "【turn1view0】 Source: open({}); Total lines: 2\nL0: truncated preview\nL1: private-page"
        cut = complete.replace("L0: truncated preview\n", "")
        self.assertEqual(("", ""), self.call(WEB, QUERY, web_result(isError=True)))
        before, after = self.call(WEB, QUERY, web_result())
        self.assertFalse(before)
        self.assertIn("Search listings", after)
        self.assertNotIn("whole page", after)
        self.assertEqual(("", ""), self.call(WEB, QUERY, web_result()))
        page = self.call(WEB, PAGE, web_result(complete))[1]
        self.assertIn("inside a wrapper", page)
        self.assertNotIn("omits lines", page)
        self.assertIn("omits lines", self.call(WEB, PAGE, web_result(cut))[1])
        self.assertEqual(("", ""), self.call(WEB, PAGE, web_result(cut)))
        with PipelineStore(self.directory).transaction() as tx:
            self.assertNotIn("private", json.dumps(tx.values("codex-turn")))
        self.send("PostCompact")
        for text in (complete.replace("2\n", "3\n"), complete.replace("L1", "L2").replace("2\n", "3\n")):
            after = self.call(WEB, {**PAGE, **QUERY}, web_result(text))[1]
            for clue in ("omits lines", "whole page", "Search listings"):
                self.assertIn(clue, after)
            self.send("PostCompact")

    def test_web_ignores_neighbors_missing_evidence_and_unpaired_events(self):
        for tool, data, result in (
                ("webSearch", QUERY, web_result()), (WEB + "_extra", QUERY, web_result()),
                (WEB, {"open": [None]}, web_result()), (WEB, {"find": []}, web_result()),
                (WEB, PAGE, web_result(" ")), (WEB, QUERY, {"content": [{"type": "image"}]}),
                (WEB, PAGE, "wrapper summary"), (WEB, PAGE, web_result(cancelled=True))):
            self.assertEqual(("", ""), self.call(tool, data, result))
        args = dict(tool_name=WEB, tool_use_id="inner", tool_input=PAGE)
        self.send("PreToolUse", **args)
        for change in ({"agent_id": "worker"}, {"turn_id": "late"}, {"tool_input": QUERY}, {}):
            self.assertEqual({}, self.send("PostToolUse", tool_response=web_result(), **{**args, **change}))
        self.assertIn("whole page", self.call(WEB, PAGE, web_result())[1])
        self.assertIn("Search listings", self.call(WEB, QUERY, web_result())[1])

    def test_web_respects_each_source_switch_and_does_not_consume_a_shell_check(self):
        data = {"literature_search_query": [{"q": "a"}], "find": [{"ref_id": "b", "pattern": "x"}]}
        result = web_result("【turn1view0】 Source: find({}); Total lines: 9\nL0: x")
        switches = {"fetch-note": "whole page", "search-note": "Search listings", "truncation-note": "omits lines"}
        for active, phrase in switches.items():
            self.options(disabled_rules=[k for k in switches if k != active])
            note = self.call(WEB, data, result)[1]
            self.assertEqual([phrase], [p for p in switches.values() if p in note])
            if active == "fetch-note":
                self.assertIn("source check", self.shell("curl https://docs.python.org/3/")[0])
        self.options(disabled_rules=list(switches))
        self.assertEqual(("", ""), self.call(WEB, data, result))

    def test_no_attempt_count_for_ambiguous_jobs(self):
        for result in ("", " ", "Process running with session ID 21", "Exit code: 0\r\n",
                       '{"running":true}', "Chunk ID: x\nProcess running with session ID 1"):
            self.assertEqual(("", ""), self.call("Bash", {"command": RUN}, result))
        for option in ("timedOut", "cancelled", "denied", "running"):
            self.assertEqual(("", ""), self.call("Bash", {"command": RUN}, "done", **{option: True}))
        self.assertEqual(("", ""), self.shell(RUN))

    def test_exact_visible_plain_body_may_only_quiet_its_own_repeat(self):
        ref = "boundary-choices.md"
        data = {"command": "Get-Content skills/test-writing/references/" + ref}
        text = receipts.source("test-writing", ref)
        self.call("Bash", data, text.replace("\n", "\r\n"))
        pre, post = self.edit(delta(), saved())
        self.assertNotIn(ref, pre)
        self.assertIn("Tests changed:", post)
        self.assertNotIn("loaded", pre + post)
        for index, observed in enumerate((text[40:], data["command"], "Exit code: 0\r\n" + text)):
            self.actor["turn_id"] = str(index)
            self.call("Bash", data, observed)
            self.assertIn(ref, self.edit(delta(), saved())[0])

    def test_reset_respects_windows_input_case_and_posix_distinctions(self):
        for cwd, expect in (("C:/App", False), ("//host/share/App", False), ("/App", True)):
            self.actor["cwd"] = cwd
            for _ in range(4):
                self.shell(RUN)
            self.edit(delta("tests/Test_Flow.py"), saved("tests/Test_Flow.py"))
            self.assertEqual(expect, "rerun note" in self.shell(RUN)[0])

    def test_relative_and_absolute_workdirs_share_only_their_own_reruns(self):
        self.actor["cwd"] = "C:/App"

        def run_in(workdir):
            data = {"cmd": RUN, "workdir": workdir}
            return self.call("exec_command", data, {"exit_code": 0, "stdout": ""})[0]

        for _ in range(4):
            run_in("web")
        self.assertNotIn("rerun note", run_in("other"))
        self.assertIn("rerun note", run_in(r"c:\App\Web"))
        path = "web/tests/test_flow.py"
        self.edit(delta(path), saved(path))
        for _ in range(4):
            self.assertNotIn("rerun note", run_in("C:/App/web"))
        self.assertIn("rerun note", run_in("web"))

    def test_codex_pre_and_post_reminders_have_independent_switches(self):
        self.options(disabled_rules=["test-change-note", "midturn-test-writing", "rerun-diagnostic-reproducer",
                                     "report-verification", "plan-existing"], disabled_skills=["skill/test-writing"])
        self.assertEqual(("", ""), self.edit(delta(), saved()))
        for _ in range(6):
            self.assertEqual(("", ""), self.shell(RUN))

    def test_user_exact_answer_and_no_call_do_not_trigger_a_continuation(self):
        self.options(codex_report_review=True)
        self.send("UserPromptSubmit", prompt="Answer exactly YES")
        self.assertEqual({}, self.send("Stop", stop_hook_active=False, last_assistant_message="YES"))
        self.actor["turn_id"] = "exact"
        self.send("UserPromptSubmit", prompt="Apply the change and answer exactly YES")
        self.edit(delta(CODE), saved(CODE))
        self.assertEqual({}, self.send("Stop", stop_hook_active=False, last_assistant_message="YES"))

    def test_joint_edits_keep_each_specific_note_until_a_complete_result(self):
        test = ("integration/signin.spec.ts", "@@\n-await page.goto('/disabled')\n+await page.goto('/active')")
        config = ("pytest.ini", "@@\n-addopts = -q\n+addopts = -v")
        vue = ("web/Queue.vue", "@@\n-<OldPanel />\n+<QueuePanel />")
        cases = [(config, test), (test, config), (vue, test), (test, vue),
                 (config, vue, test, (TEST, EDIT))]
        for i, edits in enumerate(cases):
            with self.subTest(paths=[path for path, _ in edits]):
                body = "".join(f"*** Update File: {path}\n{content}\n" for path, content in edits)
                data = {"command": "*** Begin Patch\n" + body + "*** End Patch"}
                result = ("Exit code: 0\nWall time: 0.5 seconds\nOutput:\nSuccess. Updated the following files:\n"
                          + "".join(f"M {path}\n" for path, _ in edits))
                turn = f"joint-{i}"
                failed, after = self.edit(data, saved(edits[0][0]), turn_id=turn)
                self.assertEqual("", after)
                before, after = self.edit(data, result, turn_id=turn)
                self.assertEqual(failed, before)
                self.assertEqual(1, before.count("boundary-choices.md"))
                self.assertEqual(int(config in edits), before.count("effective-quality-checks.md"))
                for ref in ("vue-structure.md", "scenario-testing.md", "visual-judgment.md"):
                    self.assertEqual(int(vue in edits), before.count(ref))
                self.assertNotIn("Assay skill note", before)
                self.assertIn("Assay report check", after)
                self.assertEqual("", self.edit(data, result, turn_id=turn)[0])

    def test_a_branch_does_not_hide_unrelated_skills_in_the_same_patch(self):
        edits = [(TEST, EDIT), ("src/core.py", "@@\n-return 1\n+return 2"),
                 ("src/other.py", "@@\n-old()\n+new()"), ("docs/guide.md", "@@\n-one\n+two")]
        for i, changes in enumerate((edits, list(reversed(edits)))):
            body = "".join(f"*** Update File: {path}\n{content}\n" for path, content in changes)
            data = {"command": "*** Begin Patch\n" + body + "*** End Patch"}
            result = saved(changes[0][0]) + "".join(f"M {path}\n" for path, _ in changes[1:])
            turn = f"mixed-{i}"
            failed, after = self.edit(data, "Error: no match", turn_id=turn)
            self.assertEqual("", after)
            note, _ = self.edit(data, result, turn_id=turn)
            self.assertEqual(failed, note)
            for name in ("boundary-choices.md", "technical-writing/SKILL.md", "code-change/SKILL.md"):
                self.assertEqual(1, note.count(name))
            self.assertNotIn("test-writing/SKILL.md", note)
            self.assertEqual("", self.edit(data, result, turn_id=turn)[0])
        self.options(disabled_skills=["skill/code-change"])
        self.shell("cat skills/technical-writing/SKILL.md", output=receipts.source("technical-writing"))
        note = self.edit(data, result)[0]
        self.assertIn("boundary-choices", note)
        self.assertNotIn("Assay skill note", note)

    def test_one_missing_ui_reference_does_not_quiet_a_second_after_its_revision_changes(self):
        ref = "scenario-testing.md"
        body = receipts.source("ui-delivery", ref)
        path = "web/Queue.vue"
        data = delta(path, "@@\n-<button>Open</button>\n+<button>Show</button>")
        self.shell("cat skills/ui-delivery/references/" + ref, output=body)
        first, _ = self.edit(data, saved(path))
        self.assertIn("visual-judgment.md", first)
        self.assertNotIn(ref, first)
        with patch.object(receipts, "source", return_value=body + " updated"):
            second, _ = self.edit(data, saved(path))
            self.assertIn(ref, second)
            self.assertNotIn("visual-judgment.md", second)
            self.assertEqual("", self.edit(data, saved(path))[0])

    def test_joint_edits_filter_individual_references_and_disabled_rules(self):
        self.options(disabled_rules=["branch-quality-checks"])
        ref = "scenario-testing.md"
        self.shell("cat skills/ui-delivery/references/" + ref, output=receipts.source("ui-delivery", ref))
        data = {"command": "*** Begin Patch\n*** Delete File: pytest.ini\n"
                           "*** Update File: web/Queue.vue\n@@\n-<OldPanel />\n+<QueuePanel />\n*** End Patch"}
        before, _ = self.edit(data, saved("pytest.ini", "D") + "M web/Queue.vue\n")
        self.assertIn("visual-judgment.md", before)
        self.assertIn("vue-structure.md", before)
        self.assertNotIn(ref, before)
        self.assertNotIn("effective-quality-checks.md", before)

    def test_context_can_identify_a_ui_test_without_a_vue_structure_change(self):
        self.shell("cat skills/test-writing/SKILL.md", output=receipts.source("test-writing"))
        path = "integration/signin.spec.ts"
        body = "@@\n-await seed('disabled')\n+await seed('active')\n await expect(page.getByRole('heading')).toBeVisible()"
        self.assertIn("boundary-choices.md", self.edit(delta(path, body), saved(path))[0])
        path = "web/Queue.vue"
        body = "@@\n <Panel>\n-<button>Open</button>\n+<button>Show</button>\n </Panel>"
        self.assertNotIn("vue-structure.md", self.edit(delta(path, body), saved(path))[0])

    def test_direct_move_checks_coverage_again_after_failure_but_quoted_example_does_not(self):
        move = "git mv src/file.py lib/file.py"
        ref = "effective-quality-checks.md"
        self.assertEqual(("", ""), self.shell("echo '" + move + "'"))
        self.assertIn(ref, self.shell(move, status=1)[0])
        self.assertIn(ref, self.call("exec_command", {"cmd": move}, "unconfirmed")[0])
        self.assertIn(ref, self.shell(move)[0])
        self.assertEqual(("", ""), self.shell(move))
        self.send("PostCompact")
        self.shell("cat skills/code-change/references/" + ref, output=receipts.source("code-change", ref))
        self.assertEqual(("", ""), self.shell(move))
        self.options(disabled_rules=["branch-quality-checks"])
        self.assertEqual(("", ""), self.shell(move))

    def test_deleted_check_configuration_uses_path_evidence_only(self):
        for path in ("pytest.ini", ".github/workflows/test.yml", "pyproject.toml", "tmp/pytest.ini"):
            with self.subTest(path=path):
                before, _ = self.edit(delta(path, "", "Delete"), saved(path, "D"), turn_id=path)
                self.assertEqual(path in ("pytest.ini", ".github/workflows/test.yml"),
                                 "effective-quality-checks.md" in before)

    def test_scoped_advice_for_config_vue_and_plans(self):
        examples = [
            ("pyproject.toml", "@@\n [tool.pytest.ini_options]\n-flag = true\n+flag = false", "effective-quality-checks"),
            ("web/useQueue.ts", "@@\n+import { ref } from 'vue'", "vue-structure.md"),
            ("web/Queue.vue", "@@\n-<OldPanel />\n+<QueuePanel />", "vue-structure.md"),
        ]
        for i, (path, body, cue) in enumerate(examples):
            with self.subTest(path=path):
                result, _ = self.edit(delta(path, body), saved(path), turn_id="choice" + str(i))
                self.assertIn(cue, result)
        path = "web/Queue.vue"
        result, _ = self.edit(delta(path, "@@\n-<button>Open</button>\n+<button>Show</button>"), saved(path))
        self.assertNotIn("vue-structure", result)
        normal = self.edit(delta("planning.md", "+# User interviews", "Add"), saved("planning.md", "A"))
        self.assertNotIn("plan check", "".join(normal))
        plan = self.edit(delta("docs/plans/queue.md", "+# Plan", "Add"), saved("docs/plans/queue.md", "A"))
        self.assertIn("plan check", plan[1])
        revised = self.edit(delta("docs/plans/menu.md", "+# Plan\n+## What already exists\n+Menu", "Add"),
                            saved("docs/plans/menu.md", "A"), turn_id="revised")
        self.assertNotIn("plan check", revised[1])

    def test_claude_uses_the_matching_branch_without_a_second_generic_note(self):
        for i, (path, old, new, ref) in enumerate([
                (TEST, "await expect(menu).toBeFocused()", "await expect(menu).toBeVisible()", "boundary-choices"),
                ("ruff.toml", "select = ['E']", "select = []", "effective-quality-checks"),
                ("src/useQueue.ts", "", "import { ref } from 'vue'", "vue-structure")]):
            data = dict(file_path=str(PROJECT / path), old_string=old, new_string=new)
            event = dict(session_id="test", prompt_id=str(i), tool_use_id=f"t{i}", cwd=str(PROJECT),
                         hook_event_name="PreToolUse", tool_name="Edit", tool_input=data)
            reply, error = cli.process(event, "claude", self.env)
            self.assertIsNone(error)
            self.assertIn(ref, self.note(reply))
            self.assertNotIn("Assay skill note", self.note(reply))

    def test_scratch_is_quiet_and_a_local_url_is_not_an_external_source(self):
        for path in ("tmp/checks/menu.spec.ts", ".private/local.py", "node_modules/ui/queue.spec.ts"):
            self.assertEqual(("", ""), self.edit(delta(path), saved(path)))
        self.assertEqual(("", ""), self.shell("curl http://127.0.0.1:8080/"))
        self.assertEqual(("", ""), self.shell("curl https://example.com/doc"))
        for command in ("curl https://docs.python.org/3/", "Invoke-WebRequest https://docs.python.org/3/"):
            pre, post = self.shell(command, turn_id=command)
            self.assertIn("Assay source check", pre)
            self.assertNotIn("permissionDecision", post)

    def test_scope_and_order_survive_competing_hints_and_off_switch(self):
        self.options(ui_edit_review=True)
        path = "web/queue.tsx"
        self.send("UserPromptSubmit", prompt="$test-writing")
        self.send("PostCompact")
        before, after = self.edit(delta(path, "@@\n-<button>Open</button>\n+<button>Show</button>"), saved(path))
        self.assertIn("Previous request", before)
        self.assertIn("Assay report check", after)
        self.assertIn("Open the affected screen", after)
        self.env = {"PLUGIN_DATA": str(self.directory / "bad")}
        (self.directory / "bad").write_text("unavailable")
        broken, reason = cli.process({**self.actor, "hook_event_name": "PreToolUse", "tool_name": "apply_patch",
                                     "tool_input": delta(), "tool_use_id": "unavailable"}, "codex", self.env)
        self.assertFalse(broken)
        self.assertIn("unavailable", reason)

    def test_ui_warning_finishes_the_request_even_when_review_is_enabled(self):
        self.options(ui_edit_review=True, codex_report_review=True)
        self.send("UserPromptSubmit", prompt="Rename the button")
        path = "src/Form.vue"
        self.edit(delta(path, "@@\n-<button>Open</button>\n+<button>Show</button>"), saved(path))
        stop = self.send("Stop", stop_hook_active=False,
                         last_assistant_message="| Status | Check | Result |\n|---|---|---|\n| Verified | smoke | |")
        self.assertEqual({"systemMessage"}, set(stop))
        self.assertIn("No review", stop["systemMessage"])
        self.actor["turn_id"] = "next"
        before, after = self.edit(delta(), saved())
        self.assertIn("boundary-choices.md", before)
        self.assertIn("Tests changed:", after)

    def test_delayed_completion_is_consumed_once_and_aborted_commands_do_not_count(self):
        for _ in range(5):
            self.call("Bash", {"command": RUN}, {"running": True, "session_id": 45})
        args = dict(tool_name="Bash", tool_input={"command": RUN}, tool_use_id="late")
        self.assertEqual({}, self.send("PreToolUse", **args))
        for _ in range(2):
            self.shell("echo pending")
        for _ in range(3):
            self.send("PostToolUse", tool_response={"exit_code": 1}, **args)
        for _ in range(3):
            self.assertNotIn("rerun note", self.shell(RUN)[0])
        self.assertIn("rerun note", self.shell(RUN)[0])

    def test_outer_result_with_code_may_request_one_review_only_when_enabled(self):
        self.edit(delta(CODE), saved(CODE))
        stop = dict(last_assistant_message="| Status | Check | Result |\n|---|---|---|\n| Verified | smoke | |",
                    stop_hook_active=False)
        self.assertEqual({}, self.send("Stop", **stop))
        self.options(codex_report_review=True)
        self.actor.update(agent_id="child", transcript_path="child.log", turn_id="child-turn")
        self.edit(delta(CODE), saved(CODE))
        self.assertEqual({}, self.send("SubagentStop", **{**stop, "agent_id": "unrelated"}))
        self.assertEqual({}, self.send("SubagentStop", **{**stop, "last_assistant_message": ""}))
        self.assertEqual({}, self.send("SubagentStop", **{**stop, "stop_hook_active": True}))
        actual = self.send("SubagentStop", **stop)
        self.assertEqual("block", actual["decision"])
        self.assertIn("Status", actual["reason"])
        self.assertEqual({}, self.send("SubagentStop", **stop))
        self.assertNotIn("continue", actual)

    def test_verified_localized_report_and_stale_turn_are_left_alone(self):
        self.options(codex_report_review=True)
        self.edit(delta(CODE), saved(CODE))
        for report in ("| Статус | Проверка | Итог |\n|---|---|---|\n| Проверено | unit | ok |",
                       "| Status | Check | Result |\n|---|---|---|\n| Verified | smoke | passed |"):
            self.assertEqual({}, self.send("Stop", last_assistant_message=report, stop_hook_active=False))
        self.assertEqual({}, self.send("Stop", last_assistant_message="Done", turn_id="other", stop_hook_active=False))

    def test_recovery_invalidates_material_and_inflight_calls_but_not_test_origins(self):
        self.edit(delta(TEST, "+await page.goto('/')", "Add"), saved(status="A"))
        self.shell("cat skills/test-writing/references/boundary-choices.md",
                   output=receipts.source("test-writing", "boundary-choices.md"))
        args = dict(tool_name="apply_patch", tool_input=delta(), tool_use_id="inflight")
        self.send("PreToolUse", **args)
        self.send("PostCompact")
        self.assertEqual({}, self.send("PostToolUse", tool_response=saved(), **args))
        before, after = self.edit(delta(), saved())
        self.assertIn("boundary-choices.md", before)
        self.assertNotIn("Tests changed:", after)

    def test_no_transcript_access_or_plaintext_command_path_or_source_in_records(self):
        with patch("runtime.skill_gate._lines", side_effect=AssertionError):
            self.shell("cat skills/test-writing/SKILL.md", output=receipts.source("test-writing"))
            self.edit(delta(), saved())
            self.shell(RUN)
        with PipelineStore(self.directory).transaction() as tx:
            payload = json.dumps(tx.values("codex-turn"))
        self.assertNotEqual("[]", payload)
        for forbidden in ("test_flow.py", "toBeFocused", "menu.spec.ts", "not-for-reading", "retained", "pytest"):
            self.assertNotIn(forbidden, payload)
