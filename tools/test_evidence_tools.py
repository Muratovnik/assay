"""Behavioral tests of the utilities, not evaluations of coding models."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from tools import command_receipt as cr
from tools import native_smoke as ns
from tools import quality_scope as qs
from tools import repro_check as repro


class ReceiptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.outputs = self.root / "receipts"
        self.outputs.mkdir()
        (self.root / "input.txt").write_text("frozen", encoding="utf-8")

    def run_code(self, code: str, **kwargs):
        return cr.capture([sys.executable, "-B", "-c", code], cwd=self.root,
                          output_parent=self.outputs, inputs=["input.txt"], **kwargs)

    def test_failed_command_and_both_streams_remain_verifiable(self) -> None:
        packet, result = self.run_code("import sys; print('partial'); print('failed', file=sys.stderr); sys.exit(7)")
        self.assertEqual("failed", result["state"])
        self.assertEqual(7, result["exit_code"])
        self.assertEqual(b"partial\n", (packet / "stdout.bin").read_bytes().replace(b"\r\n", b"\n"))
        intent, stored = cr.verify(packet, result["manifest_sha256"])
        self.assertEqual(["input.txt"], list(intent["inputs_before"]))
        self.assertEqual("failed", stored["state"])
        (packet / "stderr.bin").write_bytes(b"removed error")
        with self.assertRaisesRegex(ValueError, "receipt drift"):
            cr.verify(packet, result["manifest_sha256"])

    def test_failed_launch_is_recorded_not_discarded(self) -> None:
        packet, result = cr.capture([str(self.root / "missing-executable")], cwd=self.root,
                                     output_parent=self.outputs, inputs=["input.txt"])
        self.assertEqual("launch-error", result["state"])
        self.assertIsNone(result["exit_code"])
        self.assertTrue(result["error"])
        cr.verify(packet, result["manifest_sha256"])

    def test_timeout_remains_non_success(self) -> None:
        packet, result = self.run_code("import time; print('started', flush=True); time.sleep(10)", timeout=0.2)
        self.assertEqual("timeout", result["state"])
        self.assertIn("descendants", result["effects"])
        cr.verify(packet, result["manifest_sha256"])

    def test_input_change_is_visible_even_with_exit_zero(self) -> None:
        _, result = self.run_code("from pathlib import Path; Path('input.txt').write_text('changed')")
        self.assertEqual("completed", result["state"])
        self.assertEqual(["input.txt"], result["changed_inputs"])
        self.assertEqual(125, repro.classify(result, b"ok", b"ok", b"bad"))

    def link_input(self) -> Path:
        selected = self.root / "selected.txt"
        try:
            selected.symlink_to("input.txt")
        except OSError as error:
            self.skipTest(f"host cannot create symlink: {error}")
        return selected

    def test_stable_aliases_remain_separate_selected_inputs(self) -> None:
        self.link_input()
        packet, result = cr.capture([sys.executable, "-c", "print('ok')"],
            cwd=self.root, output_parent=self.outputs, inputs=["selected.txt", "input.txt"])
        intent, stored = cr.verify(packet, result["manifest_sha256"])
        self.assertEqual({"selected.txt", "input.txt"}, set(intent["inputs_before"]))
        self.assertEqual(intent["inputs_before"], stored["inputs_after"])
        self.assertEqual([], stored["changed_inputs"])
        self.assertEqual(0, repro.classify(result, b"ok", b"ok", b"bad"))

    def test_retargeted_or_removed_alias_cannot_classify_as_good(self) -> None:
        selected = self.link_input()
        (self.root / "other.txt").write_text("changed", encoding="utf-8")
        for replacement in ("p.symlink_to('other.txt')", "p.symlink_to('missing.txt')", "pass"):
            with self.subTest(replacement=replacement):
                selected.unlink()
                selected.symlink_to("input.txt")
                packet, result = cr.capture([sys.executable, "-c",
                    "from pathlib import Path; p=Path('selected.txt'); p.unlink(); "
                    + replacement + "; print('ok')"], cwd=self.root,
                    output_parent=self.outputs, inputs=["selected.txt"])
                self.assertEqual("completed", result["state"])
                self.assertEqual(["selected.txt"], result["changed_inputs"])
                self.assertEqual(125, repro.classify(result, b"ok", b"ok", b"bad"))
                cr.verify(packet, result["manifest_sha256"])

    def test_directory_alias_retarget_outside_cwd_is_unclassified(self) -> None:
        project = self.root / "project"
        source = project / "source"
        source.mkdir(parents=True)
        (source / "input.txt").write_text("frozen", encoding="utf-8")
        alias = project / "selected"
        try:
            alias.symlink_to("source", target_is_directory=True)
        except OSError as error:
            self.skipTest(f"host cannot create symlink: {error}")
        _, result = cr.capture([sys.executable, "-c",
            "from pathlib import Path; p=Path('selected'); p.unlink(); "
            "p.symlink_to('..', target_is_directory=True); print('ok')"],
            cwd=project, output_parent=self.outputs, inputs=["selected/input.txt"])
        self.assertEqual("completed", result["state"])
        self.assertEqual({"selected/input.txt": None}, result["inputs_after"])
        self.assertEqual(["selected/input.txt"], result["changed_inputs"])
        self.assertEqual(125, repro.classify(result, b"ok", b"ok", b"bad"))

    def test_invalid_arguments_do_not_allocate_receipts(self) -> None:
        for argv, inputs, timeout in (([], ["input.txt"], 1), ([sys.executable], [], 1),
                                      ([sys.executable], ["input.txt"], float("inf"))):
            with self.subTest(argv=argv, inputs=inputs), self.assertRaises(ValueError):
                cr.capture(argv, cwd=self.root, output_parent=self.outputs, inputs=inputs, timeout=timeout)
        self.assertEqual([], list(self.outputs.iterdir()))

    def test_receipt_is_not_verified_by_its_own_mutable_digest(self) -> None:
        packet, result = self.run_code("print('ok')")
        (packet / "manifest.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "retained digest"):
            cr.verify(packet, result["manifest_sha256"])


class NativeEventTests(unittest.TestCase):
    def trace(self, *, error: bool = False, terminal: bool = True, skill: str = "test-audit") -> str:
        events = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "id": "call-1", "input": {"skill": skill}}]}},
                  {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "call-1", "is_error": error, "content": "result"}]}}]
        if terminal:
            events.append({"type": "result", "is_error": False})
        return "\n".join(json.dumps(e) for e in events)

    def test_claude_events_must_belong_to_one_session(self) -> None:
        for index in (0, 1, 2):
            for session in ("session-b", None, "", " ", 3):
                with self.subTest(index=index, session=session), self.assertRaisesRegex(
                        ValueError, "session_id"):
                    events = [dict(json.loads(line), session_id="session-a")
                              for line in self.trace().splitlines()]
                    events[index]["session_id"] = session
                    ns.inspect_events("\n".join(map(json.dumps, events)), client="claude",
                                      required=("test-audit",))

        events = [dict(json.loads(line), session_id="session-a", parent_tool_use_id=None)
                  for line in self.trace().splitlines()]
        del events[1]["session_id"]
        observed = ns.inspect_events("\n".join(map(json.dumps, events)), client="claude",
                                     required=("test-audit",))
        self.assertEqual("observed-loader-contract", observed["status"])

    def test_child_cannot_supply_a_root_loader_result_or_terminal_success(self) -> None:
        for child_records, outcome, terminal_observed in (
                ((0,), "attempted", True), ((1,), "attempted", True),
                ((2,), "succeeded", False), ((0, 1), "succeeded", True)):
            with self.subTest(child_records=child_records):
                events = [json.loads(line) for line in self.trace().splitlines()]
                for index in child_records:
                    events[index]["parent_tool_use_id"] = "child"
                stream = "\n".join(map(json.dumps, events))
                observed = ns.inspect_events(stream, client="claude", required=("test-audit",))
                self.assertEqual("unverified", observed["status"])
                self.assertEqual(terminal_observed, observed["terminal_observed"])
                self.assertEqual([outcome], [call["outcome"] for call in observed["calls"]])
                prohibited = ns.inspect_events(stream, client="claude", forbidden=("test-audit",))
                self.assertEqual("refuted", prohibited["status"])

    def test_tool_ids_are_paired_within_the_same_agent(self) -> None:
        call, reply, terminal = self.trace().splitlines()
        child_call = json.loads(call)
        child_call["parent_tool_use_id"] = "child"
        child_call["message"]["content"][0]["input"]["skill"] = "test-writing"
        child_reply = dict(json.loads(reply), parent_tool_use_id="child")
        del child_reply["message"]["content"][0]["is_error"]
        child_reply["message"]["content"][0]["status"] = "failed"
        stream = "\n".join((call, json.dumps(child_call), reply, terminal, json.dumps(child_reply)))
        observed = ns.inspect_events(stream, client="claude", required=("test-audit",))
        self.assertEqual("observed-loader-contract", observed["status"])
        self.assertEqual(["test-writing"], [call["skill"] for call in observed["adverse_calls"]])

    def test_duplicate_keys_cannot_replace_loader_or_terminal_evidence(self) -> None:
        call, reply, terminal = self.trace().splitlines()
        duplicate_call = call.replace('"skill":', '"skill": "test-writing", "skill":')
        duplicate_reply = reply.replace('"is_error":', '"is_error": true, "is_error":')
        duplicate_terminal = terminal.replace('"is_error":', '"is_error": true, "is_error":')
        for lines, line in (((duplicate_call, reply, terminal), 1),
                            ((call, duplicate_reply, terminal), 2),
                            ((call, reply, duplicate_terminal), 3)):
            with self.subTest(line=line), self.assertRaisesRegex(
                    ValueError, f"line {line}.*duplicate JSON key"):
                ns.inspect_events("\n".join(lines), client="claude", required=("test-audit",))

    def test_requires_successful_loader_event_not_model_statement(self) -> None:
        self.assertEqual("observed-loader-contract", ns.inspect_events(self.trace(), client="claude", required=("test-audit",))["status"])
        for text in (self.trace(error=True), self.trace(terminal=False),
                     json.dumps({"type": "assistant", "message": {"content": "I used test-audit"}})):
            with self.subTest(text=text):
                self.assertEqual("unverified", ns.inspect_events(text, client="claude", required=("test-audit",))["status"])

    def test_forbidden_attempt_counts_even_when_it_failed(self) -> None:
        result = ns.inspect_events(self.trace(error=True), client="claude", forbidden=("test-audit",))
        self.assertEqual("refuted", result["status"])
        self.assertEqual(["test-audit"], result["prohibited_attempts"])

    def test_skill_conditions_match_only_the_selected_spellings(self) -> None:
        for selector, exact, spellings in (
                ("test-audit", False, {"test-audit", "assay:test-audit"}),
                ("test-audit", True, {"test-audit"}),
                ("assay:test-audit", False, {"assay:test-audit"}),
                ("other:test-audit", False, {"other:test-audit"})):
            for skill in ("test-audit", "assay:test-audit", "other:test-audit"):
                with self.subTest(selector=selector, exact=exact, skill=skill):
                    match = skill in spellings
                    observed = ns.inspect_events(self.trace(skill=skill), client="claude",
                                                 required=(selector,), exact_skill_names=exact)
                    self.assertEqual("observed-loader-contract" if match else "unverified",
                                     observed["status"])
                    self.assertEqual([] if match else [selector], observed["missing_loader_success"])
                    forbidden = ns.inspect_events(self.trace(skill=skill, error=True), client="claude",
                                                  forbidden=(selector,), exact_skill_names=exact)
                    self.assertEqual("refuted" if match else "observed-loader-contract",
                                     forbidden["status"])
                    self.assertEqual([skill] if match else [], forbidden["prohibited_attempts"])

    def test_overlapping_skill_conditions_require_exact_disambiguation(self) -> None:
        for required, forbidden in (("test-audit", "assay:test-audit"),
                                    ("assay:test-audit", "test-audit")):
            with self.subTest(required=required, forbidden=forbidden), self.assertRaisesRegex(
                    ValueError, "overlap"):
                ns.inspect_events(self.trace(), client="claude", required=(required,),
                                  forbidden=(forbidden,))
        for exact, forbidden in ((False, "other:test-audit"), (True, "assay:test-audit")):
            with self.subTest(exact=exact, forbidden=forbidden):
                observed = ns.inspect_events(self.trace(), client="claude", required=("test-audit",),
                                             forbidden=(forbidden,), exact_skill_names=exact)
                self.assertEqual("observed-loader-contract", observed["status"])
        with self.assertRaisesRegex(ValueError, "overlap"):
            ns.inspect_events(self.trace(), client="claude", required=("test-audit",),
                              forbidden=("test-audit",), exact_skill_names=True)

    def test_loader_success_needs_a_named_condition(self) -> None:
        with self.subTest(condition="none"):
            self.assertEqual("unverified", ns.inspect_events(self.trace(), client="claude")["status"])
        for name in ("", " ", "test-audit ", "test audit"):
            for choice in ("required", "forbidden"):
                with self.subTest(name=name, choice=choice), self.assertRaises(ValueError):
                    ns.inspect_events(self.trace(), client="claude", **{choice: (name,)})
            events = [json.loads(line) for line in self.trace().splitlines()]
            events[0]["message"]["content"][0]["input"]["skill"] = name
            with self.subTest(skill=name), self.assertRaisesRegex(ValueError, "malformed Skill"):
                ns.inspect_events("\n".join(map(json.dumps, events)), client="claude",
                                  forbidden=("test-audit",))
        terminal = json.dumps({"type": "result", "is_error": False})
        observed = ns.inspect_events(terminal, client="claude", forbidden=("test-writing",))
        self.assertEqual("observed-loader-contract", observed["status"])

    def test_malformed_event_types_cannot_hide_a_prohibited_attempt(self) -> None:
        call, reply, terminal = self.trace().splitlines()
        for event_type in ("", "assistant "):
            with self.subTest(event_type=event_type), self.assertRaises(ValueError):
                event = dict(json.loads(call), type=event_type)
                ns.inspect_events("\n".join((json.dumps(event), reply, terminal)), client="claude",
                                  forbidden=("test-audit",))
        stream = json.dumps({"type": "system", "subtype": "init"}) + "\n" + self.trace()
        self.assertEqual("refuted", ns.inspect_events(
            stream, client="claude", forbidden=("test-audit",))["status"])

    def test_explicit_terminal_subtype_must_confirm_success(self) -> None:
        call, reply, _ = self.trace().splitlines()
        for subtype in ("error_max_turns", "error_during_execution", "error_max_budget_usd",
                        "unknown", None, "success"):
            with self.subTest(subtype=subtype):
                terminal = json.dumps({"type": "result", "subtype": subtype, "is_error": False})
                observed = ns.inspect_events("\n".join((call, reply, terminal)), client="claude",
                                             required=("test-audit",), forbidden=("test-writing",))
                self.assertEqual(subtype == "success", observed["terminal_observed"])
                self.assertEqual("observed-loader-contract" if subtype == "success" else "unverified",
                                 observed["status"])

    def test_success_before_a_loader_call_does_not_complete_it(self) -> None:
        call, reply, terminal = self.trace().splitlines()
        for lines in ((terminal, call, reply), (call, terminal, reply)):
            with self.subTest(lines=lines):
                stream = "\n".join(lines)
                result = ns.inspect_events(stream, client="claude", required=("test-audit",))
                self.assertEqual("unverified", result["status"])
                self.assertFalse(result["terminal_observed"])
                self.assertEqual("refuted", ns.inspect_events(
                    stream, client="claude", forbidden=("test-audit",))["status"])

    def test_incomplete_tool_ids_cannot_establish_a_loader_result(self) -> None:
        for index, field in ((0, "id"), (1, "tool_use_id")):
            for value in (None, "", " ", []):
                with self.subTest(field=field, value=value):
                    events = [json.loads(line) for line in self.trace().splitlines()]
                    block = events[index]["message"]["content"][0]
                    if value is None:
                        del block[field]
                    else:
                        block[field] = value
                    with self.assertRaises(ValueError):
                        ns.inspect_events("\n".join(map(json.dumps, events)), client="claude",
                                          forbidden=("test-writing",))

    def test_forbid_only_distinguishes_plain_text_from_malformed_messages(self) -> None:
        terminal = {"type": "result", "is_error": False}
        for role in ("assistant", "user"):
            for message in (None, {}, {"content": None}, {"content": {}},
                            {"content": [None]}, {"content": [{}]}):
                with self.subTest(role=role, message=message), self.assertRaises(ValueError):
                    stream = [dict(type=role, message=message), terminal]
                    ns.inspect_events("\n".join(map(json.dumps, stream)), client="claude",
                                      forbidden=("test-writing",))
            stream = [dict(type=role, message={"content": "test-writing"}), terminal]
            result = ns.inspect_events("\n".join(map(json.dumps, stream)), client="claude",
                                       forbidden=("test-writing",))
            self.assertEqual("observed-loader-contract", result["status"])

    def test_only_the_expected_roles_can_supply_a_call_and_its_result(self) -> None:
        for index, wrong_role in ((0, "user"), (1, "assistant")):
            for nested in (False, True):
                with self.subTest(index=index, nested=nested):
                    events = [json.loads(line) for line in self.trace().splitlines()]
                    if nested:
                        events[index]["message"]["role"] = wrong_role
                    else:
                        events[index]["type"] = wrong_role
                    with self.assertRaisesRegex(ValueError, "role"):
                        ns.inspect_events("\n".join(map(json.dumps, events)), client="claude",
                                          required=("test-audit",))

    def test_tool_error_flag_may_be_absent_but_must_be_boolean_when_present(self) -> None:
        events = [json.loads(line) for line in self.trace().splitlines()]
        reply = events[1]["message"]["content"][0]
        del reply["is_error"]
        result = ns.inspect_events("\n".join(map(json.dumps, events)), client="claude",
                                   required=("test-audit",))
        self.assertEqual("observed-loader-contract", result["status"])
        for flag in (None, 0, "false"):
            with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, "is_error"):
                reply["is_error"] = flag
                ns.inspect_events("\n".join(map(json.dumps, events)), client="claude",
                                  required=("test-audit",))

    def test_explicit_tool_status_is_not_implicit_success(self) -> None:
        call, reply, terminal = self.trace().splitlines()

        def event(status: str, *, conflict: bool = False) -> str:
            record = json.loads(reply)
            block = record["message"]["content"][0]
            if not conflict:
                del block["is_error"]
            block["status"] = status
            return json.dumps(record)

        waiting = json.dumps({"type": "assistant", "message": {"content": "Waiting for a result."}})
        for replies, outcome in [([event("running")], "attempted"),
                                 ([event("failed")], "failed"),
                                 ([event("completed")], "succeeded"),
                                 ([event("running"), waiting, event("completed")], "succeeded")]:
            with self.subTest(replies=replies):
                trace = "\n".join([call, *replies, terminal])
                observed = ns.inspect_events(trace, client="claude", required=("test-audit",))
                self.assertEqual(outcome, observed["calls"][0]["outcome"])
                self.assertEqual("observed-loader-contract" if outcome == "succeeded" else "unverified",
                                 observed["status"])
                self.assertEqual("refuted", ns.inspect_events(
                    trace, client="claude", forbidden=("test-audit",))["status"])
        duplicate = json.loads(event("running"))
        duplicate["message"]["content"].extend(json.loads(event("completed"))["message"]["content"])
        for invalid in (event("unknown"), event("completed", conflict=True), json.dumps(duplicate)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ns.inspect_events("\n".join((call, invalid, terminal)), client="claude",
                                  required=("test-audit",))

    def test_failed_non_skill_call_remains_in_the_observed_record(self) -> None:
        records = [json.loads(line) for line in self.trace().splitlines()]
        records[0]["message"]["content"].append({"type": "tool_use", "name": "Read", "id": "read-1", "input": {"file_path": "missing.txt"}})
        records[1]["message"]["content"].append({"type": "tool_result", "tool_use_id": "read-1", "is_error": True, "content": "not found"})
        result = ns.inspect_events("\n".join(json.dumps(x) for x in records), client="claude", required=("test-audit",))
        self.assertEqual("observed-loader-contract", result["status"])
        self.assertEqual("Read", result["adverse_calls"][0]["tool"])
        self.assertEqual("failed", result["adverse_calls"][0]["outcome"])

    def test_codex_shell_mentions_are_not_fabricated_activation(self) -> None:
        text = '\n'.join(json.dumps(x) for x in [
            {"type": "item.completed", "item": {"type": "command_execution", "command": "cat skills/test-audit/SKILL.md", "exit_code": 0}},
            {"type": "turn.completed"}])
        self.assertEqual("unverified", ns.inspect_events(text, client="codex", required=("test-audit",))["status"])

    def test_truncated_and_duplicate_native_events_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ns.inspect_events('{"type":', client="claude")
        first = self.trace().splitlines()[0]
        with self.assertRaisesRegex(ValueError, "duplicate Skill"):
            ns.inspect_events(first + "\n" + self.trace(), client="claude")


# Controlled CLI stand-in exercises real subprocess/capture plumbing. This is
# not a real ESLint/TypeScript integration run and never claims to be one.
FAKE_TOOL = r'''
import json, sys
from pathlib import Path
a = sys.argv[1:]
if '--version' in a:
    print('fixture-tool-1')
elif '--print-config' in a:
    print(json.dumps({'rules': {'no-eval': [0 if Path(a[-1]).name == 'off.js' else 2]}}))
elif '--showConfig' in a:
    print(json.dumps({'files': ['good.js']}))
elif '--listFilesOnly' in a:
    print(str(Path('good.js').resolve()))
else:
    path = Path(a[-1]).resolve()
    messages = [{'ruleId': 'no-eval', 'severity': 2, 'message': 'forbidden'}] if path.name == 'bad.js' else []
    print(json.dumps([{'filePath': str(path), 'messages': messages}]))
    sys.exit(1 if messages else 0)
'''


class QualityScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.out = self.root / "receipts"
        self.out.mkdir()
        self.entry = self.root / "fixture_tool.py"
        self.entry.write_text(FAKE_TOOL, encoding="utf-8")
        for name in ("good.js", "bad.js", "off.js", "tsconfig.json"):
            (self.root / name).write_text("{}\n", encoding="utf-8")

    def probe(self, **kwargs):
        return qs.probe(node=sys.executable, entry=self.entry, root=self.root,
                        output_parent=self.out, inputs=["fixture_tool.py"], **kwargs)

    def test_rule_config_and_both_controls_are_observed(self) -> None:
        result = self.probe(kind="eslint", file="good.js", rule="no-eval", invalid="bad.js", valid="good.js")
        self.assertEqual("observed", result["status"])
        self.assertEqual("pass", result["control_detection"])
        self.assertTrue(result["receipts"])

    def test_disabled_rule_and_missing_selected_file_refute_scoped_claims(self) -> None:
        self.assertEqual("refuted", self.probe(kind="eslint", file="off.js", rule="no-eval")["status"])
        result = self.probe(kind="tsc", project="tsconfig.json", required_files=["good.js", "bad.js"])
        self.assertEqual("refuted", result["status"])
        self.assertEqual(["bad.js"], result["missing_required_files"])

    def test_file_selection_is_not_type_checking(self) -> None:
        result = self.probe(kind="tsc", project="tsconfig.json", required_files=["good.js"])
        self.assertEqual("selection-only", result["status"])
        self.assertIn("does not type-check", result["limits"])

    def test_parser_error_wrong_file_and_unrelated_diagnostic_do_not_prove_rule(self) -> None:
        path = (self.root / "bad.js").resolve()
        for record in ({"filePath": str(path), "messages": [{"fatal": True}]},
                       {"filePath": str(self.root / "good.js"), "messages": [{"ruleId": "no-eval", "severity": 2}]}):
            with self.subTest(record=record), self.assertRaises(ValueError):
                qs.diagnostic([record], file=path, rule="no-eval")
        self.assertFalse(qs.diagnostic([{"filePath": str(path), "messages": [{"ruleId": "other", "severity": 2}]}], file=path, rule="no-eval"))
        with self.assertRaises(ValueError):
            qs.severity(False)


class ReproducerTests(unittest.TestCase):
    def test_control_changed_between_read_and_capture_is_unclassified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, "work")
            root.mkdir()
            output = Path(tmp, "out")
            output.mkdir()
            (root / "good").write_bytes(b"ok")
            (root / "bad").write_bytes(b"no")
            (root / "subject").write_bytes(b"input")

            def change_then_capture(*args, **kwargs):
                (root / "good").write_bytes(b"new")
                return cr.capture(*args, **kwargs)

            argv = ["repro_check", "--execute", "--cwd", str(root), "--output-parent", str(output),
                    "--good-stdout", "good", "--bad-stdout", "bad", "--input", "subject",
                    "--", sys.executable, "-c", "import sys; sys.stdout.write('ok')"]
            stdout = io.StringIO()
            with mock.patch.object(sys, "argv", argv), mock.patch.object(repro, "capture", change_then_capture), \
                    contextlib.redirect_stdout(stdout):
                self.assertEqual(125, repro.main())
            report = json.loads(stdout.getvalue())
            intent, recorded = cr.verify(Path(report["receipt"]), report["retain_externally"])
            self.assertEqual(cr.digest(b"new"), intent["inputs_before"]["good"])
            self.assertEqual([], recorded["changed_inputs"])

    def test_control_paths_are_checked_again_after_the_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, "work")
            root.mkdir()
            output = Path(tmp, "out")
            output.mkdir()
            (root / "good").write_bytes(b"ok")
            (root / "bad").write_bytes(b"no")
            (root / "subject").write_bytes(b"input")
            selected = root / "selected"
            argv = ["repro_check", "--execute", "--cwd", str(root), "--output-parent", str(output),
                    "--good-stdout", "selected", "--bad-stdout", "bad", "--input", "subject",
                    "--", sys.executable, "-c"]
            emit = "import sys; sys.stdout.write('ok')"
            try:
                selected.symlink_to("selected")
            except OSError as error:
                self.skipTest(f"host cannot create symlink: {error}")
            with mock.patch.object(sys, "argv", [*argv, emit]), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(125, repro.main())
            self.assertEqual([], list(output.iterdir()))
            change = "from pathlib import Path; p = Path('selected'); p.unlink(); p.symlink_to({!r}); "
            for target, verdict, drift in ((None, 0, []), ("bad", 125, ["selected"]),
                                           ("selected", 125, ["selected"])):
                with self.subTest(target=target):
                    selected.unlink()
                    selected.symlink_to("good")
                    setup = change.format(target) if target else ""
                    stdout = io.StringIO()
                    with mock.patch.object(sys, "argv", [*argv, setup + emit]), contextlib.redirect_stdout(stdout):
                        self.assertEqual(verdict, repro.main())
                    report = json.loads(stdout.getvalue())
                    _, recorded = cr.verify(Path(report["receipt"]), report["retain_externally"])
                    self.assertEqual(drift, recorded["changed_inputs"])
                    if target == "selected":
                        self.assertIsNone(recorded["inputs_after"]["selected"])

    def test_good_bad_and_unknown_are_distinct(self) -> None:
        result = {"state": "completed", "exit_code": 0, "changed_inputs": []}
        self.assertEqual(0, repro.classify(result, b"good", b"good", b"bad"))
        self.assertEqual(1, repro.classify(result, b"bad", b"good", b"bad"))
        self.assertEqual(125, repro.classify(result, b"other", b"good", b"bad"))
        for state in ("failed", "timeout", "launch-error"):
            self.assertEqual(125, repro.classify({**result, "state": state}, b"bad", b"good", b"bad"))

    def test_equal_controls_are_refused_before_the_command_runs(self) -> None:
        for good, bad, verdict, ran in ((b"ok", b"ok", 125, False), (b"ok", b"no", 0, True)):
            with self.subTest(good=good, bad=bad), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp, "work")
                root.mkdir()
                output = Path(tmp, "out")
                output.mkdir()
                (root / "good").write_bytes(good)
                (root / "bad").write_bytes(bad)
                marker = root / "ran"
                command = f"import pathlib, sys; pathlib.Path({str(marker)!r}).touch(); sys.stdout.write('ok')"
                argv = ["repro_check", "--execute", "--cwd", str(root), "--output-parent", str(output),
                        "--good-stdout", "good", "--bad-stdout", "bad", "--input", "good", "--",
                        sys.executable, "-c", command]
                with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(verdict, repro.main())
                self.assertEqual(ran, marker.exists())
                self.assertEqual(ran, any(output.iterdir()))


if __name__ == "__main__":
    unittest.main()
