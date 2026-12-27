"""Offline skill-check and reminder contracts; no model delegation is exercised."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


activation = load_module("delegation_activation", ROOT / "hooks/runtime/activation.py")
reminders = load_module("delegation_reminders", ROOT / "skills/route-subagents/scripts/skill_reminder.py")


class SkillCheckActivationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "hooks").mkdir()
        for path in ("catalog.toml", "hooks/activation-rules.toml"):
            shutil.copyfile(ROOT / path, self.root / path)
        catalog = tomllib.loads((self.root / "catalog.toml").read_text(encoding="utf-8"))
        self.skills = [asset["id"] for asset in catalog["assets"] if asset["kind"] == "skill"]
        # Simulate installed entries using the real catalog and skill map.
        # Content is immaterial to the check; native discovery is not tested.
        for asset in catalog["assets"]:
            if asset["kind"] == "skill":
                target = self.root / asset["path"] / "SKILL.md"
                target.parent.mkdir(parents=True)
                target.write_text("Fixture for " + asset["id"] + "\n", encoding="utf-8")
        # The hook reads the wait line from the installed reference.
        self.reference = self.root / "skills/route-subagents/references/claude-code-routing.md"
        self.reference.parent.mkdir()
        shutil.copyfile(ROOT / self.reference.relative_to(self.root), self.reference)
        self.rules, self.fingerprint = activation.load_rules(self.root)

    def decide(self, prompt, rules=None):
        return activation.evaluate(
            {"hook_event_name": "UserPromptSubmit", "prompt": prompt},
            self.rules if rules is None else rules,
        )

    def listed(self, text):
        # The list ends its line; other start lines may follow.
        section = text.split("Skills: ", 1)[1].split("\n", 1)[0].rstrip(".")
        return [entry.split(" - ", 1)[0] for entry in section.split("; ")]

    def write_map(self, transform):
        path = self.root / "hooks/activation-rules.toml"
        path.write_text(transform(path.read_text(encoding="utf-8")), encoding="utf-8")

    def test_request_fixtures_select_only_explicit_skills(self):
        cases = json.loads((ROOT / "tools/fixtures/hooks/prompts.json").read_text(encoding="utf-8"))
        self.assertTrue(cases)
        for case in cases:
            with self.subTest(prompt=case["prompt"]):
                result = self.decide(case["prompt"])
                self.assertEqual(case["rules"], result["rule_ids"])
                self.assertIn("Assay skill check", result["context"])
                self.assertLessEqual(len(result["rule_ids"]), 2)

    def test_ordinary_wording_in_any_language_gets_the_same_check_and_no_selection(self):
        prompts = ("Research alternatives using subagents", "Найди готовые плагины для этого",
                   "Поищи, есть ли что-то готовое", "Encuentra complementos existentes",
                   "既存のプラグインを探して", "Как это сделать в десктопном приложении?", "2 + 2",
                   "Implement SECRET_SENTINEL")
        results = [self.decide(prompt) for prompt in prompts]
        for prompt, result in zip(prompts, results):
            with self.subTest(prompt=prompt):
                self.assertEqual([], result["rule_ids"])
                self.assertEqual(results[0]["context"], result["context"])
        text = results[0]["context"]
        self.assertTrue(text.isascii())
        self.assertNotIn("SECRET_SENTINEL", text)
        # Announce on change in one sentence; nothing when no skill applies.
        self.assertIn("missing tool does not make a skill inapplicable", text)
        self.assertIn("Before any other tool call, load each applicable skill absent from context", text)
        self.assertIn("even if it needs a tool you lack. Report missing access", text)
        self.assertIn("Reuse unchanged guidance in context", text)
        self.assertIn("On first use or a change of skills", text)
        self.assertIn("Omit it for exact output formats", text)
        self.assertIn("`assay:code-change`", text)
        self.assertIn("Say nothing about skills when none applies", text)
        self.assertIn("Never repeat the announcement", text)
        self.assertIn("skip an obvious match, briefly say why without backticks", text)
        self.assertNotIn("Assay: none", text)
        self.assertNotIn("final reply", text)
        self.assertIn("grants no authority", text)
        self.assertLessEqual(len(text), activation.MAX_CHECK)

    def test_the_check_names_loaded_skills_and_defers_to_codex_announcements(self):
        plain = self.decide("anything")["context"]
        loaded = activation.evaluate({"hook_event_name": "UserPromptSubmit", "prompt": "anything"}, self.rules,
                                     loaded=["code-change", "test-writing"])["context"]
        self.assertIn("Already loaded in this session: code-change, test-writing. Skills: ", loaded)
        self.assertNotIn("Already loaded", plain)
        self.assertEqual(self.listed(plain), self.listed(loaded))
        codex = activation.evaluate({"hook_event_name": "UserPromptSubmit", "prompt": "anything"}, self.rules,
                                    client="codex")["context"]
        self.assertIn("Follow user and client disclosure rules", codex)
        self.assertNotIn("same announcement", codex)
        self.assertNotIn("same announcement", plain)
        self.assertEqual(self.listed(plain), self.listed(codex))

    def test_names_only_clients_get_decision_cues_without_silent_selection(self):
        events = ("use test-writing", "Review the UI", "2 + 2", "use code-change")
        for client in ("codex", "claude"):
            choices = []
            for prompt in events:
                event = {"hook_event_name": "UserPromptSubmit", "prompt": prompt}
                answer = activation.evaluate(event, self.rules, client=client)
                choices.append(answer["rule_ids"])
                self.assertIn("choose boundaries first", answer["context"])
                self.assertIn("evaluate before selecting cases", answer["context"])
                self.assertIn("authorized delegation", answer["context"])
                self.assertIn("usability", answer["context"])
                # A question of choice can come with no task; the check is all that reaches it.
                self.assertIn("approaches: find past decisions", answer["context"])
            self.assertEqual([["explicit:skill/test-writing"], [], [], ["explicit:skill/code-change"]], choices)

    def test_recovery_advice_fits_both_existing_start_messages(self):
        # Keep the original fixed-text budgets independent of the catalog
        # and worker path. The whole rendered check is bounded separately.
        root = str((self.root / "skills").resolve())
        for client, request, worker in (("claude", 775, 712), ("codex", 828, 831)):
            for render, budget in ((activation.skill_check, request), (activation.subagent_check, worker)):
                with self.subTest(client=client, render=render.__name__):
                    message = render(self.rules, client=client)
                    self.assertEqual(1, message.count("Chunk long reads. Recover only gaps."))
                    self.assertIn("Report missing access", message)
                    if render is activation.subagent_check:
                        self.assertIn("Explain test changes", message)
                        message = message.replace(root, "")
                    advice, _, entries = message.partition(" Skills: ")
                    self.assertTrue(entries)
                    self.assertLessEqual(len(advice), budget)
                    self.assertLessEqual(len(message), activation.MAX_CHECK)

    def test_codex_progress_names_the_chosen_procedure_without_an_extra_message(self):
        request = {"hook_event_name": "UserPromptSubmit", "prompt": "Check the available evidence"}
        text = activation.evaluate(request, self.rules, client="codex")["context"]
        guidance = text.split(" Skills: ", 1)[0]
        for cue in ("on each request", "Honor explicit choices and limits", "If allowed",
                    "If names are private, describe only the work", "original request and updates",
                    "Before other tools", "unless current in context", "No extra authority",
                    "After reading", "newly chosen procedure once in updates", "action first",
                    "reason first", "separate line", "procedure and its skill",
                    "no extra message", "exact formats"):
            with self.subTest(cue=cue):
                self.assertIn(cue, guidance)
        self.assertNotIn("or the set still fits", guidance)
        self.assertIn("Never repeat the announcement", guidance)
        self.assertIn(activation.ANNOUNCE_EXAMPLE, guidance)
        self.assertLessEqual(len(guidance), 845, "keep the pre-procedure Codex prompt budget")
        for client, event in (("claude", request), ("codex", {"hook_event_name": "SubagentStart"})):
            with self.subTest(client=client, event=event["hook_event_name"]):
                other = activation.evaluate(event, self.rules, client=client)["context"]
                self.assertIn("Assay skill check", other)
                self.assertNotIn("newly chosen procedure", other)
        disabled, _ = activation.load_rules(self.root, disabled_rules=["skill-check"])
        self.assertEqual("", activation.evaluate(request, disabled, client="codex")["context"])

    def test_check_names_every_installed_skill_once(self):
        listed = self.listed(self.decide("anything")["context"])
        self.assertEqual(sorted(name.split("/", 1)[1] for name in self.skills), sorted(listed))
        self.assertEqual(len(listed), len(set(listed)))

    def test_disabled_or_missing_skill_leaves_the_check_and_its_explicit_choice(self):
        rules, fingerprint = activation.load_rules(self.root, disabled_skills=["skill/route-subagents"])
        self.assertNotEqual(self.fingerprint, fingerprint)
        self.assertNotIn("route-subagents", self.listed(self.decide("x", rules)["context"]))
        self.assertEqual([], self.decide("$route-subagents", rules)["rule_ids"])
        (self.root / "skills/route-subagents/SKILL.md").unlink()
        rules, _ = activation.load_rules(self.root)
        self.assertNotIn("route-subagents", self.listed(self.decide("x", rules)["context"]))
        self.assertEqual(["explicit:skill/code-change"], self.decide("Use code-change", rules)["rule_ids"])

    def test_check_can_be_disabled_and_retired_rule_ids_stay_valid(self):
        rules, fingerprint = activation.load_rules(self.root, disabled_rules=["skill-check"])
        self.assertNotEqual(self.fingerprint, fingerprint)
        self.assertEqual({"rule_ids": [], "context": ""}, self.decide("Найди готовые плагины", rules))
        selected = self.decide("Use code-change", rules)
        self.assertEqual(["explicit:skill/code-change"], selected["rule_ids"])
        self.assertNotIn("Assay skill check", selected["context"])
        retired, _ = activation.load_rules(self.root, disabled_rules=["delegation", "research", "reuse-lookup"])
        self.assertIn("Assay skill check", self.decide("x", retired)["context"])
        with self.assertRaises(ValueError):
            activation.load_rules(self.root, disabled_rules=["no-such-rule"])

    def test_a_subagent_gets_its_own_check_at_start(self):
        # A subagent never receives the per-request check; its start carries one.
        def start(agent_type, rules=None):
            return activation.evaluate({"hook_event_name": "SubagentStart", "agent_id": "a1",
                                        "agent_type": agent_type}, self.rules if rules is None else rules)
        text = start("general-purpose")["context"]
        self.assertIn("Assay skill check for this subagent", text)
        self.assertIn("skills your packet names apply", text)
        self.assertIn("Open your first message with one short sentence naming each skill in backticks", text)
        self.assertIn("do not restate it in your report", text)
        self.assertIn("Omit it for no skills or an exact format", text)
        # Said at the start, so a report need not be refused and written again for lacking it.
        self.assertIn("your report carries its checks as a table `Status | Check | Result`", text)
        self.assertNotIn("Assay: none", text)
        self.assertNotIn("instructions ask for the same announcement", text)
        codex = activation.evaluate({"hook_event_name": "SubagentStart", "agent_id": "a1",
                                     "agent_type": "general-purpose"}, self.rules, client="codex")["context"]
        self.assertNotIn("same announcement", codex)
        self.assertIn("Follow user and client disclosure rules", codex)
        self.assertIn("If names are private, describe only the work", codex)
        self.assertIn("If allowed, open", codex)
        for variant in (text, codex):
            self.assertIn("Only the primary delegates", variant)
        self.assertEqual(sorted(self.listed(text)), sorted(self.listed(codex)))
        # The named root holds Assay skills alone: workers sent there for another skill found nothing.
        root = str((self.root / "skills").resolve())
        for variant in (text, codex):
            self.assertIn(f"<name>/SKILL.md under {root} for Assay skills, others at the path "
                          "your packet or skill list gives", variant)
        self.assertEqual(sorted(name.split("/", 1)[1] for name in self.skills), sorted(self.listed(text)))
        self.assertEqual(text, start("assay:evidence-reviewer")["context"])
        disabled, _ = activation.load_rules(self.root, disabled_rules=["skill-check", "report-form", "wait-form"])
        self.assertEqual("", start("general-purpose", disabled)["context"])
        self.assertEqual("", activation.evaluate({"hook_event_name": "SubagentStop", "agent_id": "a1"},
                                                 self.rules)["context"])

    def test_a_subagent_is_told_its_report_language_and_budget_at_start(self):
        # A language setting for replies reaches subagents too; the report goes to a model, in English.
        def start(rules, client=None):
            return activation.evaluate({"hook_event_name": "SubagentStart", "agent_id": "a1",
                                        "agent_type": "general-purpose"}, rules, client=client)["context"]
        for client in (None, "codex"):
            text = start(self.rules, client)
            self.assertIn("report to the launcher in English", text)
            self.assertIn("even under another reply language", text)
            # Only a language named for the report changes it: one named for a file or a comment does not.
            self.assertIn("unless the packet sets the report language itself", text)
            self.assertIn("A file or comment language does not set it", text)
            # Deliverables for people are not translated into English.
            self.assertIn("deliverables keep their readers' language", text)
            self.assertIn("within about 1,500 tokens unless the packet sets another budget", text)
            self.assertIn("keep every finding, evidence pointer, check and unresolved issue", text)
            self.assertIn("original packet and updates", text)
            self.assertIn("version and caveats", text)
            self.assertIn("When the packet fixes an exact output format, follow it instead", text)
            self.assertIn("Assay skill check for this subagent", text)
        # The main session keeps the owner's reply language.
        self.assertNotIn("Assay report form", self.decide("Найди готовые плагины")["context"])
        # Each rule turns off alone.
        without_check, _ = activation.load_rules(self.root, disabled_rules=["skill-check"])
        self.assertIn(activation.report_form(self.rules), start(without_check, "codex"))
        only_report, _ = activation.load_rules(self.root, disabled_rules=["skill-check", "wait-form"])
        self.assertEqual(activation.report_form(self.rules), start(only_report, "codex"))
        without_form, _ = activation.load_rules(self.root, disabled_rules=["report-form"])
        self.assertNotIn("Assay report form", start(without_form))
        self.assertIn("Assay skill check for this subagent", start(without_form))
        # Every subagent pays for it at start; keep it short.
        self.assertLess(len(activation.report_form(self.rules)) + len(activation.wait_form(self.rules, client="codex")), 850)

    def test_a_claude_subagent_is_told_how_to_wait_for_a_long_run_at_start(self):
        # A packet carries the wait only when its launcher foresaw one; the start reaches every worker.
        def start(rules, client=None):
            return activation.evaluate({"hook_event_name": "SubagentStart", "agent_id": "a1",
                                        "agent_type": "general-purpose"}, rules, client=client)["context"]
        for client in (None, "claude"):
            text = start(self.rules, client)
            self.assertIn("Assay wait form for this subagent", text)
            self.assertIn("Start a long run with `run_in_background` and its own deadline", text)
            # The loop ends before the client's 180 s move, and the tool's timeout lets it.
            self.assertIn("`timeout 170 bash -c 'until <the run has ended>; do sleep 5; done'`", text)
            self.assertIn("the Bash tool's `timeout` at 200000", text)
            self.assertIn("not by ending your turn", text)
            self.assertIn("After 30 minutes in total", text)
            self.assertIn("behind a machine-wide lock, end your turn once and name the run's output file", text)
            self.assertIn("A packet that says how to wait wins", text)
            # The other start lines stay.
            self.assertIn("Assay skill check for this subagent", text)
            self.assertIn("Assay report form for this subagent", text)
        # Codex has no move to the background at 180 s nor this tool timeout.
        codex = start(self.rules, "codex")
        self.assertIn("Assay wait form", codex)
        self.assertIn("completion, failure or explicit handoff", codex)
        self.assertIn("service", codex)
        self.assertNotIn("run_in_background", codex)
        self.assertNotIn("timeout 170", codex)
        # The main session gets no wait form.
        self.assertNotIn("Assay wait form", self.decide("Найди готовые плагины")["context"])
        # It turns off alone, and stays when the other two are off.
        without_wait, _ = activation.load_rules(self.root, disabled_rules=["wait-form"])
        self.assertNotIn("Assay wait form", start(without_wait))
        self.assertNotIn("Assay wait form", start(without_wait, "codex"))
        self.assertIn("Assay report form for this subagent", start(without_wait))
        only_wait, _ = activation.load_rules(self.root, disabled_rules=["skill-check", "report-form"])
        self.assertEqual(activation.wait_form(self.rules), start(only_wait))
        # Every Claude subagent pays for it at start, waiting or not; keep it short.
        self.assertLess(len(activation.wait_form(self.rules)), 500)

    def test_the_wait_line_has_one_source_and_its_loss_costs_only_that_line(self):
        def start():
            return activation.evaluate({"hook_event_name": "SubagentStart", "agent_id": "a1",
                                        "agent_type": "general-purpose"}, self.rules, client="claude")["context"]
        original = self.reference.read_text(encoding="utf-8")
        # A changed reference changes what the worker is told, with no copy to edit in the hook.
        self.reference.write_text(original.replace("timeout 170 bash", "timeout 150 bash"), encoding="utf-8")
        self.assertIn("`timeout 150 bash -c 'until", start())
        self.assertNotIn("timeout 170", start())
        for label, text in (("no section", "# Claude Code\n\n> Another quoted line.\n"),
                            ("no quoted line", "\n## Waiting inside a background worker\n\nProse.\n\n"
                                               "## Next\n\n> Another quoted line.\n"),
                            ("no file", None)):
            with self.subTest(label=label):
                if text is None:
                    self.reference.unlink()
                else:
                    self.reference.write_text(text, encoding="utf-8")
                self.assertNotIn("Assay wait form", start())
                self.assertIn("Assay skill check for this subagent", start())
                self.assertIn("Assay report form for this subagent", start())

    def test_skill_map_must_cover_the_catalog_with_short_ascii_cues(self):
        cue = self.rules[0]["cue"]
        for label, transform in (
            ("missing", lambda text: text.replace('skill = "skill/code-change"', 'skill = "skill/test-writing"')),
            ("schema", lambda text: text.replace("schema = 2", "schema = 1")),
            ("non-ascii", lambda text: text.replace(cue, "написание тестов", 1)),
            ("long", lambda text: text.replace(cue, "x" * (activation.MAX_CUE + 1), 1)),
            ("patterns", lambda text: text.replace(f'cue = "{cue}"',
                                                   "cue = \"tests\"\npatterns = ['^x']")),
        ):
            with self.subTest(label=label):
                original = (self.root / "hooks/activation-rules.toml").read_text(encoding="utf-8")
                self.write_map(transform)
                with self.assertRaises(ValueError):
                    activation.load_rules(self.root)
                (self.root / "hooks/activation-rules.toml").write_text(original, encoding="utf-8")

    def test_explicit_context_is_english_bounded_and_not_authorization(self):
        event = {"hook_event_name": "UserPromptSubmit", "prompt": "Используй route-subagents для SECRET_SENTINEL"}
        original = copy.deepcopy(event)
        result = activation.evaluate(event, self.rules)
        self.assertEqual(original, event)
        self.assertEqual({"rule_ids", "context"}, set(result))
        self.assertEqual(["explicit:skill/route-subagents"], result["rule_ids"])
        hint = activation.context(result["rule_ids"], self.rules)
        self.assertIn("before substantial solo work", hint)
        self.assertIn("already-authorized", hint)
        self.assertIn("read-only", hint)
        self.assertNotIn("SECRET_SENTINEL", result["context"])
        self.assertTrue(result["context"].isascii())
        self.assertLessEqual(len(hint), activation.MAX_CONTEXT)

    def test_restore_preserves_relevance_check_not_authority(self):
        text = activation.context(["explicit:skill/evidence-research", "explicit:skill/route-subagents"],
                                  self.rules, restored=True)
        self.assertIn("Previous request", text)
        self.assertIn("Recheck relevance", text)
        self.assertIn("already-authorized", text)
        self.assertLessEqual(len(text), activation.MAX_CONTEXT)

    def test_non_prompt_events_do_not_create_new_intent(self):
        for name in ("PreToolUse", "PostToolUse", "SessionStart", "PostCompact"):
            with self.subTest(name=name):
                result = activation.evaluate({"hook_event_name": name, "prompt": "Use code-change"}, self.rules)
                self.assertEqual({"rule_ids": [], "context": ""}, result)

    def test_modified_method_invalidates_the_fingerprint(self):
        path = self.root / "skills/route-subagents/SKILL.md"
        path.write_text(path.read_text(encoding="utf-8") + "Changed procedure\n", encoding="utf-8")
        self.assertNotEqual(self.fingerprint, activation.load_rules(self.root)[1])

    def test_package_revision_and_active_checks_are_part_of_the_restore_scope(self):
        self.assertNotEqual(self.fingerprint, activation.load_rules(self.root, disabled_rules=["report-form"])[1])
        version = self.root / "VERSION"
        version.write_text("1.0.0\n", encoding="utf-8")
        previous = activation.load_rules(self.root)[1]
        version.write_text("1.0.1\n", encoding="utf-8")
        self.assertNotEqual(previous, activation.load_rules(self.root)[1])


class DelegationReminderTests(unittest.TestCase):
    def test_session_reminder_reaches_planning_before_launch(self):
        for source in ("startup", "resume", "clear", "compact", "fork"):
            for environment, routing in (({}, False), ({"ASSAY_ROUTING_CONFIG": "routing.json"}, True)):
                with self.subTest(source=source, routing=routing):
                    result = reminders.reminder({"hook_event_name": "SessionStart", "source": source}, environment)
                    output = result["hookSpecificOutput"]
                    self.assertEqual({"hookEventName", "additionalContext"}, set(output))
                    self.assertIn("before substantial solo work", output["additionalContext"])
                    self.assertIn("does not authorize delegation", output["additionalContext"])
                    self.assertIn("workers must not spawn", output["additionalContext"])
                    self.assertLessEqual(len(output["additionalContext"]), 1200)

    def test_planning_reaches_delegation_requests_in_any_wording(self):
        # No hook recognizes delegation wording; the session reminder carries
        # the planning step, so whatever the wording it arrives before the agent
        # starts solo work.
        rules, _ = activation.load_rules(ROOT)
        session = reminders.reminder({"hook_event_name": "SessionStart", "source": "startup"}, {})
        session_text = session["hookSpecificOutput"]["additionalContext"]
        for prompt in ("Use subagents", "Research alternatives using subagents.",
                       "Можешь использовать субагентов для этого ревью.",
                       "Run this with subagents in parallel.",
                       "Распараллель это через агентов.",
                       "Use a workflow to review the diff."):
            with self.subTest(prompt=prompt):
                decision = activation.evaluate({"hook_event_name": "UserPromptSubmit", "prompt": prompt}, rules)
                channels = (session_text, decision.get("context") or "")
                self.assertTrue(any("before substantial solo work" in text for text in channels))

    def test_no_launch_or_settings_mutation(self):
        event = {"hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_input": {"prompt": "SECRET"}}
        before = copy.deepcopy(event)
        result = reminders.reminder(event, {})
        self.assertEqual(before, event)
        self.assertNotIn("SECRET", json.dumps(result))
        self.assertEqual({"hookEventName", "additionalContext"}, set(result["hookSpecificOutput"]))
        self.assertEqual({}, reminders.reminder({"hook_event_name": "PreToolUse", "tool_name": "read_file"}, {}))


if __name__ == "__main__":
    unittest.main()
