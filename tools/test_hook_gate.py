"""The Claude hook's early exit: which tool calls it answers before loading the checks, and that it answers them alike.

The oracle is the full path itself. Whenever the gate answers a call, `cli.process` on the same
event, with configured and seeded stores, must return {} and leave every stored record as it was.
The gate may send more calls the full path than needed; it must never answer one the full path
would answer or record.
"""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import activation, cli, gate, midturn, predicates, reruns, skill_gate, sources, state
from route_evidence import route_table
from route_evidence.pipeline_store import PipelineStore

ENTRY = ROOT / "hooks/runtime/cli.py"
NOW = 1_000_000.0
# Modules the full path loads and the early exit must not: the rules, the stores and everything behind them.
CHECKS = ("route_evidence.core", "route_evidence.pipeline_store", "runtime.activation", "runtime.branches",
          "runtime.state", "sqlite3", "tomllib")
# No event run builds the command parser; its help formatter alone loads shutil and locale.
HEAVY = (*CHECKS, "argparse")
CLEAN = {k: v for k, v in os.environ.items()
         if not k.startswith(("ASSAY_", "CLAUDE_PLUGIN", "PLUGIN_DATA", "CLAUDE_CODE_EFFORT"))}


def event(tool, data=None, **fields):
    return {"hook_event_name": "PreToolUse", "session_id": "session-1", "cwd": "/work", "tool_name": tool,
            "tool_input": {} if data is None else data, **fields}


def raw(value):
    return json.dumps(value).encode()


# Calls no check reads, by tool class: (tool, input).
QUIET = [
    ("Grep", {"pattern": "TODO"}), ("Glob", {"pattern": "**/*.py"}), ("ToolSearch", {"query": "select:Monitor"}),
    ("mcp__planning__claim_work_item", {"id": "X-1"}), ("mcp__planning__apply_work_item_changes", {"questions": []}),
    ("mcp__planning__apply_work_item_changes", {"id": "X-1", "comment": {"body": "done"}}), ("Monitor", {}), ("TaskStop", {}), ("SendMessage", {}),
    ("Read", {"file_path": "/work/src/app.py"}), ("Read", {"file_path": "/work/skills/parser/references/x.md"}),
    ("Read", {"file_path": "/work/skills/parser/SKILL.md.bak"}), ("Read", "not an object"),
    ("Skill", {"skill": "assay:code-change"}),
    ("Read", {"file_path": "/work/skills/code-change/SKILL.md"}),
    ("Read", {"file_path": "C:\\cache\\skills\\test-writing\\SKILL.md"}),
    ("Read", {"file_path": "/work/skills/unknown-skill/SKILL.md"}),
    ("Edit", {"file_path": "/work/notes.txt"}), ("Edit", {"file_path": "/work/tmp/probe.py"}),
    ("Write", {"file_path": "/work/node_modules/pkg/index.js"}), ("Write", {"file_path": "/work/CLAUDE.md"}),
    ("MultiEdit", {"file_path": "/work/docs/plans/next.md"}), ("NotebookEdit", {"notebook_path": "/work/a.ipynb"}),
    ("Edit", {"file_path": None}), ("Edit", {}),
    ("Bash", {"command": "git status"}), ("Bash", {"command": "curl -sS http://localhost:8080/health"}),
    ("Bash", {"command": "curl -I https://docs.example.dev/guide"}), ("Bash", {"command": "git commit -m 'curl https://x.io'"}),
    ("Bash", {"command": "python -c 'print(1)'"}), ("PowerShell", {"command": "Get-ChildItem -Recurse"}),
    ("Bash", {}), ("Bash", {"command": 5}),
]
# Calls a check reads: (tool, input).
FULL = [
    ("Agent", {"description": "x"}), ("Task", {}), ("SubagentHandback", {"message": "done"}),
    ("WebFetch", {"url": "https://docs.example.dev"}),
    ("WebSearch", {"query": "hooks"}), ("AskUserQuestion", {"questions": []}),
    ("mcp__planning__create_work_item_request", {"id": "X-1"}),
    ("mcp__planning__apply_work_item_changes", {"id": "X-1", "questions": [{"prompt": "Which?"}]}),
    ("Edit", {"file_path": "/work/src/app.py"}), ("Write", {"file_path": "/work/tests/test_app.py"}),
    ("Edit", {"file_path": "/work/ruff.toml"}), ("Edit", {"file_path": "/work/pyproject.toml"}),
    ("Edit", {"file_path": "/work/.github/workflows/check.yml"}),
    ("MultiEdit", {"file_path": "/work/README.md"}), ("Edit", {"file_path": "/work/web/Panel.vue"}),
    ("NotebookEdit", {"notebook_path": "/work/src/model.py"}), ("Write", {"file_path": "/work/skills/x/SKILL.md"}),
    # Test files the mid-turn note has no row for: the test note reads them.
    ("Edit", {"file_path": "/work/tests/fixtures/expected.json"}), ("Edit", {"file_path": "/work/web/Panel.test.tsx"}),
    ("Bash", {"command": "curl -sL https://docs.example.dev/guide/hooks -o guide.html"}),
    ("Bash", {"command": "pytest -q tools"}), ("Bash", {"command": "uv run python tools/check.py"}),
    ("PowerShell", {"command": "pwsh -NoProfile -File tmp/e2e/run.ps1"}),
    ("PowerShell", {"command": "Invoke-WebRequest https://pypi.org/simple/x"}),
    ("PowerShell", {"command": "node -e 'await page.screenshot()'"}),
    ("mcp__playwright__browser_snapshot", {}),
    ("mcp__node_repl__js", {"code": "await page.locator('body').ariaSnapshot()"}),
]


class PredicateTests(unittest.TestCase):
    def test_python_inline_quotes_keep_the_call_and_exclude_examples(self):
        for shell, command, expected in [
            ("Bash", r'python -c "page.screenshot(path=\"x.png\")"', "capture"),
            ("Bash", "python -c \"page.screenshot(path='x.png')\"", "capture"),
            ("Bash", r'python -c "print(\"page.screenshot()\")"', None),
            ("Bash", "python -c \"print('page.screenshot()')\"", None),
            ("Bash", r'python -c "print(\"x\")"; echo "page.screenshot()"', None),
            ("Bash", r'python -c "print(\"x\"); page.aria_snapshot()"', "capture"),
            ("PowerShell", 'python -c "page.screenshot(path=`"x.png`")"', "capture"),
            ("PowerShell", 'python -c "print(`"page.screenshot()`")"', None),
            ("PowerShell", 'python -c "page.screenshot(path=""x.png"")"', "capture"),
            ("PowerShell", 'python -c "print(""page.screenshot()"")"', None),
        ]:
            with self.subTest(shell=shell, command=command):
                self.assertEqual(expected, predicates.browser_observation(shell, {"command": command}))

    def test_browser_capture_belongs_to_the_script(self):
        def classify(command):
            return predicates.browser_observation("Bash", {"command": command})

        for search in ['node --version; rg -F "page.screenshot(" docs',
                       'python read.py && echo "await page.ariaSnapshot()"',
                       'node -e "console.log(1)"; rg -F "page.screenshot(" docs',
                       """python -c 'print("page.screenshot()")'""",
                       "py - <<'PY'\n# page.aria_snapshot()\nx = r'''await readSurface(page)'''\nPY",
                       "@'\nf.write('''page.screenshot()\n'@ | python3 -"]:
            with self.subTest(search=search):
                self.assertIsNone(classify(search))
        for script in ['node -e "await ready(); await page.screenshot()"',
                       "python -c 'page.screenshot()'",
                       "python - <<'PY'\npage.aria_snapshot()\nPY",
                       "@'\nf.write('''await readSurface(page)''')\npage.screenshot()\n'@ | python3.11 -",
                       "python -c 'print(f\"{page.screenshot()}\")'",
                       "@'\nawait page.screenshot()\n'@ | node --input-type=module",
                       "@'\nawait page.screenshot()\n'@ | Set-Content shot.cjs\nnode shot.cjs",
                       "echo ok;" + "\n" * 26_000 + "node -e 'await page.screenshot()'"]:
            with self.subTest(script=script):
                self.assertEqual("capture", classify(script))

    def test_the_checks_use_the_predicates_the_gate_reads(self):
        # One definition each, so the gate and the checks cannot drift apart.
        self.assertIs(predicates.classify, midturn.classify)
        self.assertIs(predicates.external, midturn.external)
        self.assertIs(predicates.signature, reruns.signature)
        self.assertIs(predicates.LOADED_SKILL, skill_gate.receipts.LOADED_SKILL)
        self.assertIs(predicates.SKILL_FILE, midturn.SKILL_FILE)
        self.assertIsNot(midturn.SKILL_FILE, skill_gate.receipts.LOADED_SKILL)
        self.assertIs(predicates.reading_profile, cli.reading_profile)
        self.assertIs(predicates.owner_question, gate.owner_question)
        self.assertIs(predicates.owner_question, sources.owner_question)

    def test_the_gate_sends_every_tool_a_check_owns_the_full_path(self):
        owned = (route_table.SPAWN["claude"]["tools"] | {skill_gate.HANDBACK, midturn.QUESTION}
                 | midturn.WEB)
        self.assertLessEqual(owned, gate.FULL)

    def test_predicates_and_gate_import_without_the_checks(self):
        program = ("import json, sys\n"
                   f"sys.path.insert(0, {str(ROOT / 'hooks')!r})\n"
                   "import runtime.gate\n"
                   "print(json.dumps(sorted(m for m in sys.modules if m.startswith(('runtime', 'route_evidence')) "
                   f"or m in {list(HEAVY)!r} or m in ('dataclasses', 'hashlib', 'pathlib'))))\n")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", program], capture_output=True, timeout=60, env=CLEAN)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["runtime", "runtime.gate", "runtime.predicates", "runtime.scratch"], json.loads(result.stdout))


class GateRuleTests(unittest.TestCase):
    def test_calls_no_check_reads_are_answered(self):
        for tool, data in QUIET:
            with self.subTest(tool=tool, data=data):
                self.assertIs(True, gate.quiet(raw(event(tool, data))))

    def test_calls_a_check_reads_take_the_full_path(self):
        for tool, data in FULL:
            with self.subTest(tool=tool, data=data):
                self.assertIs(False, gate.quiet(raw(event(tool, data))))

    def test_a_reading_role_takes_the_full_path_with_or_without_a_plugin_prefix(self):
        for role in ("evidence-reviewer", "assay:evidence-reviewer", "official-docs-researcher",
                     "other:assay:official-docs-researcher"):
            with self.subTest(role=role):
                self.assertIs(False, gate.quiet(raw(event("Grep", agent_type=role, agent_id="a1"))))
                self.assertIs(False, gate.quiet(raw(event("Grep", agent_type=role))))
        for role in ("general-purpose", "assay:worker", "evidence-reviewer-x", ""):
            with self.subTest(role=role):
                self.assertIs(True, gate.quiet(raw(event("Grep", agent_type=role, agent_id="a1"))))

    def test_a_subagent_without_its_type_takes_the_full_path(self):
        # Its role is known only from the record its start left.
        self.assertIs(False, gate.quiet(raw(event("Grep", agent_id="a1"))))
        self.assertIs(False, gate.quiet(raw(event("Grep", agent_id=""))))
        self.assertIs(False, gate.quiet(raw(event("Grep", agent_type=["evidence-reviewer"], agent_id="a1"))))

    def test_other_events_take_the_full_path(self):
        for name in ("UserPromptSubmit", "PostToolUse", "PostToolUseFailure", "SubagentStart", "SubagentStop",
                     "SessionStart", "SessionEnd", "Stop", "PostCompact", None):
            with self.subTest(name=name):
                self.assertIs(False, gate.quiet(raw({**event("Grep"), "hook_event_name": name})))

    def test_malformed_or_oversized_input_takes_the_full_path(self):
        ok = raw(event("Grep"))
        self.assertIs(True, gate.quiet(ok))
        padded = ok + b" " * (gate.MAX_INPUT - len(ok))
        self.assertIs(True, gate.quiet(padded))
        for value in (b"", b"not json", b"[]", b"null", ok + b" " * (gate.MAX_INPUT + 1 - len(ok)),
                      b'{"hook_event_name":"PreToolUse","tool_name":"Grep","tool_name":"Grep"}',
                      b'{"hook_event_name":"PreToolUse","tool_name":"Grep","n":NaN}',
                      b'{"hook_event_name":"PreToolUse","tool_name":"Gr\xffep"}', b"[" * 100_000,
                      raw({**event("Grep"), "tool_name": {}}), raw({k: v for k, v in event("Grep").items() if k != "tool_name"}),
                      "not bytes"):
            with self.subTest(value=value[:60]):
                self.assertIs(False, gate.quiet(value))

    def test_only_a_claude_event_run_reads_input_early(self):
        class Stdin:
            def __init__(self):
                self.buffer = io.BytesIO(b"payload")

        for argv in (["--client", "codex"], ["event", "--client", "codex"], ["doctor", "--client", "claude"],
                     ["--client=claude"], ["--client", "claude", "replay", "--input", "x"], []):
            with self.subTest(argv=argv), patch.object(sys, "stdin", Stdin()) as stdin:
                self.assertIsNone(gate.read(argv))
                self.assertEqual(0, stdin.buffer.tell())  # Left for the full path to read.
        for argv in (["--client", "claude"], ["event", "--client", "claude"]):
            with self.subTest(argv=argv), patch.object(sys, "stdin", Stdin()):
                self.assertEqual(b"payload", gate.read(argv))


class ParityTests(unittest.TestCase):
    """Whenever the gate answers, the full path answers {} and changes no stored record."""

    STORES = ("", "profile-boundaries", "skill-gate", "skill-note", "rerun-note", "test-change")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.data = Path(temporary.name)
        self.environment = {"PLUGIN_DATA": str(self.data)}
        # Each store holds a live and an expired record, so even the expiry sweep of an opened
        # transaction shows as a change.
        for store in self.STORES:
            with PipelineStore(self.data / store, clock=lambda: NOW - 2_000).transaction() as tx:
                tx.put("seed", "expired", {"v": 1}, NOW - 1_000)
                tx.put("seed", "live", {"v": 2}, NOW + 1_000)
        # A transcript, named by its session's id as Claude names it, that already ran the shell
        # scenarios four times since the owner's message.
        self.transcript = self.data / "0f8fad5b-d9cb-469f-a165-70867728950e.jsonl"
        lines = [{"type": "user", "message": {"role": "user", "content": "run the checks"}, "uuid": "u1"}]
        for index in range(4):
            calls = [{"type": "tool_use", "id": f"t{index}-{n}", "name": tool, "input": data}
                     for n, (tool, data) in enumerate(QUIET + FULL) if tool in predicates.SHELLS and isinstance(data, dict)]
            lines.append({"type": "assistant", "cwd": "/work", "message": {"role": "assistant", "content": calls}})
            lines.append({"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": call["id"], "content": "ok"} for call in calls]}})
        self.transcript.write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")

    def test_only_completed_runs_reach_the_rerun_note(self):
        item = event("Bash", {"command": "pytest -q tools"}, transcript_path=str(self.transcript), tool_use_id="next")
        lines = self.transcript.read_text(encoding="utf-8").splitlines(keepends=True)
        self.transcript.write_text("".join(line for line in lines if json.loads(line)["type"] == "assistant"),
                                   encoding="utf-8")
        self.assertEqual(({}, None), cli.process(item, "claude", self.environment, clock=lambda: NOW))
        self.transcript.write_text("".join(lines), encoding="utf-8")
        output, error = cli.process(item, "claude", self.environment, clock=lambda: NOW)
        self.assertIsNone(error)
        self.assertIn("run 5", output["hookSpecificOutput"]["additionalContext"])

    def contents(self):
        rows = {}
        for path in sorted(self.data.rglob("routing-v2.sqlite3")):
            db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
            try:
                rows[path.parent.relative_to(self.data).as_posix()] = db.execute(
                    "SELECT kind, id, payload, expires FROM records ORDER BY kind, id").fetchall()
            finally:
                db.close()
        return rows

    def corpus(self):
        identities = ({"transcript_path": str(self.transcript)},
                      {"transcript_path": str(self.transcript), "agent_id": "a1", "agent_type": "general-purpose"},
                      {"agent_id": "a2", "agent_type": "assay:worker", "prompt_id": "p1"})
        for tool, data in QUIET + FULL:
            for number, identity in enumerate(identities):
                yield event(tool, data, tool_use_id=f"call-{number}", **identity)

    def test_the_full_path_answers_every_gated_call_with_nothing_and_records_nothing(self):
        before, answered = self.contents(), 0
        self.assertEqual({store or "." for store in self.STORES}, set(before))
        for item in self.corpus():
            if not gate.quiet(raw(item)):
                continue
            answered += 1
            with self.subTest(tool=item["tool_name"], data=item["tool_input"], agent=item.get("agent_id")):
                self.assertEqual(({}, None), cli.process(item, "claude", self.environment, clock=lambda: NOW))
                self.assertEqual(before, self.contents())
        self.assertEqual(len(QUIET) * 3, answered)

    def test_the_corpus_reaches_the_checks_and_the_gate_may_pass_more_than_they_answer(self):
        # Shows the oracle can fail: calls sent the full path do get notes, refusals or records.
        reached, passed_quietly = 0, 0
        for item in self.corpus():
            if gate.quiet(raw(item)):
                continue
            before = self.contents()
            result, error = cli.process(item, "claude", self.environment, clock=lambda: NOW)
            self.assertIsNone(error)
            if result or before != self.contents():
                reached += 1
            else:
                passed_quietly += 1  # The gate is a superset: this call needed no full path.
        self.assertGreater(reached, len(FULL))
        self.assertGreater(passed_quietly, 0)


class StoreTests(unittest.TestCase):
    """A Claude tool call that will record nothing opens no store transaction; Codex keeps its own."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.data = Path(temporary.name)
        self.rules, self.fingerprint = activation.load_rules(ROOT)
        self.opened = []
        original = PipelineStore.transaction

        def transaction(store):
            self.opened.append(Path(store.directory).name)
            return original(store)

        opened = patch.object(PipelineStore, "transaction", transaction)
        opened.start()
        self.addCleanup(opened.stop)

    def apply(self, client, item, context="", outcome=None):
        self.opened.clear()
        decision = state.apply(item, client, {"rule_ids": [], "context": context}, self.rules, self.fingerprint,
                               str(self.data), outcome=outcome, clock=lambda: NOW)
        return decision, list(self.opened)

    def test_a_claude_call_with_no_context_opens_no_transaction(self):
        item = event("Grep", tool_use_id="call-1", transcript_path="/logs/session-1.jsonl")
        self.assertEqual(({"rule_ids": [], "context": ""}, []), self.apply("claude", item))
        # A reply with context is recorded as delivered, and a guard keeps its transaction.
        self.assertEqual([self.data.name], self.apply("claude", item, context="note")[1])
        self.assertEqual([self.data.name], self.apply("claude", item, outcome="guard")[1])

    def test_a_codex_call_keeps_its_transaction_and_its_compaction_restore(self):
        item = event("exec", tool_use_id="call-1", transcript_path="/logs/rollout-1.jsonl")
        self.assertEqual([self.data.name], self.apply("codex", item)[1])
        rule = next(iter(self.rules))
        key = state.identity(item, "codex")
        with PipelineStore(self.data, clock=lambda: NOW).transaction() as tx:
            tx.put("hook-context", key, {"rules": [rule["id"]], "fingerprint": self.fingerprint,
                                         "pending_restore": True, "id": key, "at": NOW}, NOW + 100)
        decision, opened = self.apply("codex", {**item, "tool_use_id": "call-2"})
        self.assertIn("recheck relevance after compaction", decision["context"])
        self.assertEqual([self.data.name], opened)

    def test_a_claude_session_call_skips_the_profile_lookup_and_a_subagent_or_codex_call_keeps_it(self):
        worker = "11111111-2222-7333-8444-555555555555"
        environment = {"PLUGIN_DATA": str(self.data)}
        for client, agent in (("codex", worker), ("claude", "a1")):
            start = {"hook_event_name": "SubagentStart", "session_id": "session-1", "cwd": "/work",
                     "agent_id": agent, "agent_type": "evidence-reviewer"}
            self.assertEqual({}, cli.reviewer_boundary(start, client, environment, clock=lambda: NOW))
        top = event("Write", transcript_path="/logs/" + worker + ".jsonl")
        self.opened.clear()
        self.assertEqual({}, cli.reviewer_boundary(top, "claude", environment, clock=lambda: NOW))
        self.assertEqual([], self.opened)
        for client, item in (("codex", top), ("claude", event("Write", agent_id="a1"))):
            with self.subTest(client=client, agent=item.get("agent_id")):
                self.opened.clear()
                result = cli.reviewer_boundary(item, client, environment, clock=lambda: NOW)
                self.assertEqual("deny", result["hookSpecificOutput"]["permissionDecision"])
                self.assertEqual(["profile-boundaries"], self.opened)


class EntryTests(unittest.TestCase):
    """The real entry, run as the manifest runs it, in a fresh interpreter."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.environment = {**CLEAN, "PLUGIN_DATA": temporary.name}

    def run_entry(self, payload, client="claude"):
        program = ("import json, runpy, sys\n"
                   f"sys.argv = [{str(ENTRY)!r}, '--client', {client!r}]\n"
                   "code = 0\n"
                   "try:\n    runpy.run_path(sys.argv[0], run_name='__main__')\n"
                   "except SystemExit as exc:\n    code = exc.code\n"
                   f"print(json.dumps([code, sorted(set({list(HEAVY)!r}) & set(sys.modules))]), file=sys.stderr)\n")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", program], input=payload, capture_output=True,
                                timeout=60, env=self.environment)
        lines = result.stderr.decode().splitlines()
        code, heavy = json.loads(lines[-1])
        return code, result.stdout, lines[:-1], heavy

    def test_a_gated_call_prints_the_empty_reply_without_loading_the_checks(self):
        code, stdout, errors, heavy = self.run_entry(raw(event("Grep", {"pattern": "x"})))
        self.assertEqual((0, [], []), (code, errors, heavy))
        # The same bytes the full path prints for an empty result.
        _, full, _, loaded = self.run_entry(raw(event("Read", agent_id="a1")))
        self.assertEqual(sorted(CHECKS), loaded)
        self.assertEqual(full, stdout)
        self.assertEqual(b"{}", stdout.strip())

    def test_a_call_the_gate_passes_reaches_the_full_path_with_its_input(self):
        code, stdout, errors, heavy = self.run_entry(raw(event("Edit", {"file_path": "/work/src/app.py"})))
        self.assertEqual((0, []), (code, errors))
        self.assertIn("assay:code-change", json.loads(stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(sorted(CHECKS), heavy)

    def test_invalid_input_fails_on_the_full_path_as_before(self):
        oversized = raw(event("Grep")) + b" " * gate.MAX_INPUT
        for payload in (b"", b"not json", oversized, b'{"hook_event_name":"PreToolUse","tool_name":"Grep","n":NaN}'):
            with self.subTest(payload=payload[:40]):
                code, stdout, errors, _ = self.run_entry(payload)
                self.assertEqual(1, code)
                self.assertEqual(b"", stdout)
                self.assertEqual(["Assay: invalid or unavailable hook input/configuration; no payload was recorded."],
                                 errors)

    def test_a_codex_call_always_takes_the_full_path(self):
        code, stdout, errors, heavy = self.run_entry(raw(event("Grep", transcript_path="/logs/rollout-1.jsonl")),
                                                     client="codex")
        self.assertEqual((0, b"{}", []), (code, stdout.strip(), errors))
        self.assertEqual(sorted(CHECKS), heavy)

    def codex_tool_call(self, tool, data=None, **extra):
        fields = {"turn_id": "turn-1", "transcript_path": "/logs/rollout-1.jsonl", **extra}
        payload = raw(event(tool, data, **fields))
        code, stdout, errors, _ = self.run_entry(payload, client="codex")
        self.assertEqual((0, []), (code, errors))
        return json.loads(stdout)

    def test_browser_observation_reaches_both_clients_once_without_echoing_input(self):
        private = "private-user-record.png"
        capture = {"command": f"node -e 'await page.screenshot({{path: \"{private}\"}})'"}
        for client, tool in (("codex", "Bash"), ("claude", "PowerShell")):
            with self.subTest(client=client):
                writer = {"command": "@'\nwith open('sample.spec.ts', 'a') as f:\n"
                          "    f.write(\"\"\"\nawait page.screenshot()\n\"\"\")\n'@ | python -"}
                before = raw(event(tool, writer, turn_id="first", prompt_id="first"))
                code, stdout, errors, _ = self.run_entry(before, client)
                self.assertEqual((0, {}, []), (code, json.loads(stdout), errors))
                payload = raw(event(tool, capture, turn_id="first", prompt_id="first"))
                code, stdout, errors, _ = self.run_entry(payload, client)
                self.assertEqual((0, []), (code, errors))
                output = json.loads(stdout)["hookSpecificOutput"]
                self.assertEqual({"hookEventName", "additionalContext"}, set(output))
                self.assertEqual("PreToolUse", output["hookEventName"])
                self.assertIn("readSurface", output["additionalContext"])
                self.assertIn("reopen", output["additionalContext"])
                self.assertNotIn(private, output["additionalContext"])
                repeated = raw(event("mcp__playwright__browser_snapshot", turn_id="first", prompt_id="first"))
                self.assertEqual({}, json.loads(self.run_entry(repeated, client)[1]))
        for path in Path(self.environment["PLUGIN_DATA"]).rglob("*"):
            if path.is_file():
                self.assertNotIn(private.encode(), path.read_bytes())

    def test_browser_cue_is_bounded_by_turn_and_not_repeated_after_an_explicit_reading(self):
        check = {"code": "const view = await readSurface(page, {context}); await page.screenshot()"}
        first = self.codex_tool_call("mcp__node_repl__js", check)["hookSpecificOutput"]
        self.assertEqual({"hookEventName", "additionalContext"}, set(first))
        self.assertIn("view.review", first["additionalContext"])
        self.assertIn("inconclusive", first["additionalContext"])
        capture = {"command": "node -e 'await page.locator(\"main\").ariaSnapshot()'"}
        self.assertEqual({}, self.codex_tool_call("Bash", capture))
        for identity in ({"turn_id": "turn-2"}, {"agent_id": "worker"}):
            with self.subTest(identity=identity):
                note = self.codex_tool_call("Bash", capture, **identity)
                self.assertIn("readSurface", note["hookSpecificOutput"]["additionalContext"])
        self.assertEqual({}, self.codex_tool_call("Bash", capture, turn_id=None))

    def test_ui_note_does_not_make_an_image_or_a_file_search_a_browser_review(self):
        for command in ["rg 'await page.screenshot()' src", "echo 'await page.ariaSnapshot()'",
                        "node check.js", "python -c 'pyautogui.screenshot()'", "npm run test:browser",
                        "cat ./skills/ui-delivery/assets/playwright/layout.mjs", None, 1]:
            with self.subTest(command=command):
                self.assertEqual({}, self.codex_tool_call("Bash", {"command": command}))
        self.assertEqual({}, self.codex_tool_call("view_image", {"path": "portrait.png"}))
        self.assertEqual({}, self.codex_tool_call("mcp__test__browser_click"))
        self.assertIn("additionalContext", self.codex_tool_call(
            "mcp__other_name__browser_take_screenshot")["hookSpecificOutput"])

    def test_browser_note_respects_disabled_skill_rule_and_store(self):
        config = Path(self.environment["PLUGIN_DATA"]) / "hooks.json"
        self.environment["ASSAY_HOOK_CONFIG"] = str(config)
        for i, options in enumerate(({"disabled_rules": ["ui-rendered-review"]},
                                     {"disabled_skills": ["skill/ui-delivery"]}, {"state_dir": None})):
            with self.subTest(options=options):
                config.write_text(json.dumps(options), encoding="utf-8")
                self.assertEqual({}, self.codex_tool_call("mcp__playwright__browser_snapshot", turn_id=f"t{i}"))

    def assert_source_refusal(self, result):
        output = result["hookSpecificOutput"]
        self.assertEqual("PreToolUse", output["hookEventName"])
        self.assertEqual("deny", output["permissionDecision"])
        self.assertTrue(output["permissionDecisionReason"].startswith("Assay source check:"))
        self.assertIn("one or two source checks", output["permissionDecisionReason"])

    def test_codex_native_questions_share_one_refusal_per_turn(self):
        self.assert_source_refusal(self.codex_tool_call("request_user_input"))
        self.assertEqual({}, self.codex_tool_call("request_user_input"))
        self.assertEqual({}, self.codex_tool_call("request_user_input_async"))
        self.assert_source_refusal(self.codex_tool_call("request_user_input_async", turn_id="turn-2"))
        self.assertEqual({}, self.codex_tool_call("request_user_input_async", turn_id="turn-2"))

    def test_codex_planning_questions_respect_the_addressee(self):
        single = "mcp__planning__create_work_item_request"
        batch = "mcp__planning__apply_work_item_changes"
        owner = {"kind": "question", "prompt": "Which?", "fields": [{"id": "answer", "type": "text"}]}
        peer = {**owner, "addressees": ["another-session"]}
        self.assertEqual({}, self.codex_tool_call(single, {"id": "X-1", **peer}))
        self.assertEqual({}, self.codex_tool_call(batch, {"id": "X-1", "questions": [peer]}))
        self.assertEqual({}, self.codex_tool_call(batch, {"id": "X-1", "claim": True}))
        self.assert_source_refusal(self.codex_tool_call(batch, {"id": "X-1", "questions": [peer, owner]}))
        self.assertEqual({}, self.codex_tool_call(batch, {"id": "X-1", "questions": [peer, owner]}))
        self.assert_source_refusal(self.codex_tool_call(single, {"id": "X-1", **owner}, turn_id="turn-2"))

    def test_codex_question_refusal_requires_a_turn_and_keeps_agents_and_sessions_apart(self):
        tool = "request_user_input"
        self.assertEqual({}, self.codex_tool_call(tool, turn_id=None))
        self.assert_source_refusal(self.codex_tool_call(tool))
        self.assertEqual({}, self.codex_tool_call(tool, cwd="/other/work"))
        for identity in ({"session_id": "new-session"}, {"transcript_path": "/logs/worker.jsonl"}, {"agent_id": "worker"}):
            with self.subTest(identity=identity):
                self.assert_source_refusal(self.codex_tool_call(tool, **identity))
                self.assertEqual({}, self.codex_tool_call(tool, **identity))

    def test_codex_ephemeral_top_level_turn_gets_a_refusal_and_can_retry(self):
        tool = "request_user_input"
        self.assert_source_refusal(self.codex_tool_call(tool, transcript_path=None))
        self.assertEqual({}, self.codex_tool_call(tool, transcript_path=None))
        self.assert_source_refusal(self.codex_tool_call(tool, transcript_path=None, turn_id="turn-2"))

    def test_codex_unidentified_worker_does_not_spend_the_parent_prompt(self):
        question = "request_user_input_async"
        capture = "mcp__playwright__browser_snapshot"
        for tool in (question, capture):
            self.assertEqual({}, self.codex_tool_call(tool, agent_type="worker", transcript_path=None))
        self.assert_source_refusal(self.codex_tool_call(question, transcript_path=None))
        self.assertIn("hookSpecificOutput", self.codex_tool_call(capture, transcript_path=None))
        self.assert_source_refusal(self.codex_tool_call(question, agent_type="worker", agent_id="w",
                                                       transcript_path=None))
        self.assertEqual({}, self.codex_tool_call(question, agent_type="worker", agent_id="w",
                                                 transcript_path=None))

    def test_codex_question_sources_can_be_disabled_and_claude_notes_stay_off(self):
        self.assertEqual({}, self.codex_tool_call("Edit", {"file_path": "/work/src/app.py"}))
        config = Path(self.environment["PLUGIN_DATA"]) / "hooks.json"
        config.write_text(json.dumps({"disabled_rules": ["question-sources"]}), encoding="utf-8")
        self.environment["ASSAY_HOOK_CONFIG"] = str(config)
        self.assertEqual({}, self.codex_tool_call("request_user_input"))

    def test_an_event_run_reads_its_command_line_as_the_parser_does(self):
        for argv in cli.EVENT_RUNS:
            with self.subTest(argv=argv):
                built, parsed = cli.arguments(list(argv))
                self.assertIsNone(built)
                self.assertEqual(vars(cli.command_parser().parse_args(list(argv))), vars(parsed))
        for argv in (["--client", "claude", "--settings", "x.json"], ["doctor", "--client", "codex"],
                     ["--client=claude"]):
            with self.subTest(argv=argv):
                built, parsed = cli.arguments(argv)
                self.assertIsNotNone(built)
                self.assertEqual(vars(cli.command_parser().parse_args(argv)), vars(parsed))


if __name__ == "__main__":
    unittest.main()
