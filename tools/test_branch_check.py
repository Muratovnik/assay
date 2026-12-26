"""Claude branch check: a turn whose own actions meet a loaded skill's reading condition, without that reference read, continues once; no model runs."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import activation, branches
from runtime.cli import process
from hook_material import material

REFERENCE = "C:\\agent\\.claude\\plugins\\cache\\assay\\assay\\0.25.0\\skills\\evidence-research\\references\\search-and-coverage.md"
OTHER = "C:\\agent\\.claude\\plugins\\cache\\assay\\assay\\0.25.0\\skills\\evidence-research\\references\\evidence-and-claims.md"
CLAIM_RU = "Ни один из найденных навыков не делает того, что вы описали; поведения «пример ≠ граница» нет нигде."
CLAIM_EN = "There are no existing skills that challenge an idea this way."


def prompt(text="Are there skills that push back on an idea?"):
    return {"type": "user", "message": {"role": "user", "content": text}}


def said(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


def tool(name, data, ident):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": ident, "name": name, "input": data}]}}


def returned(ident, text="ok"):
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": ident, "content": text}]}}


def load(skill="assay:evidence-research", ident="s1"):
    return [tool("Skill", {"skill": skill}, ident), returned(ident, material(skill))]


def read(path=REFERENCE, ident="r1"):
    skill, relative = path.replace("\\", "/").split("/skills/")[1].split("/", 1)
    return [tool("Read", {"file_path": path}, ident), returned(ident, material(skill, relative))]


class TranscriptCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.base = {"session_id": "session", "cwd": "work"}

    def transcript(self, *entries, name="session.jsonl"):
        path = self.directory / name
        flat = [item for entry in entries for item in (entry if isinstance(entry, list) else [entry])]
        path.write_text("".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in flat), encoding="utf-8")
        return str(path)

    def stop(self, *entries, last="", **extra):
        return branches.stopped({**self.base, "hook_event_name": "Stop", "transcript_path": self.transcript(*entries),
                                 "last_assistant_message": last, **extra})

    def feedback(self, result, event="Stop"):
        self.assertNotIn("decision", result)
        output = result["hookSpecificOutput"]
        self.assertEqual({"hookEventName", "additionalContext"}, set(output))
        self.assertEqual(event, output["hookEventName"])
        return output["additionalContext"]


class CoverageCheckTests(TranscriptCase):
    def test_an_absence_claim_without_the_reference_continues_the_turn(self):
        text = self.feedback(self.stop(prompt(), load(), said(CLAIM_RU)))
        self.assertIn("search-and-coverage.md", text)
        self.assertIn("нет нигде", text)  # The claim is quoted so the agent can find it.
        self.assertIn("The answer already given stands", text)
        self.assertIn("Assay branch check", text)

    def test_nothing_to_change_closes_on_a_few_words_that_name_and_claim_nothing(self):
        text = self.feedback(self.stop(prompt(), load(), said(CLAIM_RU)))
        self.assertIn("a few words in the reply's language saying the answer is unchanged", text)
        self.assertIn("Naming the skill or reference or saying the work complies gives the user nothing", text)
        # The agent must not feel it owes a change in place of the form it no longer writes.
        self.assertIn("nothing needs changing only to show the check had an effect", text)
        self.assertIn("corrections that would change the user's code, conclusions or decisions", text)
        self.assertNotIn("one short line", text)
        # A claim already limited to its scope is not a correction to report.
        self.assertIn("naming that scope needs no correction", text)

    def test_reading_the_reference_in_this_context_silences_the_check(self):
        self.assertEqual({}, self.stop(prompt(), load(), read(), said(CLAIM_RU)))
        # A read in an earlier turn of the same context still counts.
        self.assertEqual({}, self.stop(prompt("first"), load(), read(), said("ok"), prompt(), said(CLAIM_EN)))
        # Printing it with a shell command counts as reading it.
        shell = [tool("Bash", {"command": f"cat '{REFERENCE}'"}, "b1"),
                 returned("b1", material("evidence-research", "references/search-and-coverage.md"))]
        self.assertEqual({}, self.stop(prompt(), load(), shell, said(CLAIM_EN)))

    def test_reference_cannot_straddle_a_request_in_another_directory(self):
        call, result = read()
        boundary = {**prompt(), "cwd": "another"}
        note = self.feedback(self.stop(prompt(), load(), call, boundary, result, said(CLAIM_EN)))
        self.assertIn("search-and-coverage.md", note)
        self.assertEqual({}, self.stop(prompt(), load(), said(CLAIM_EN), boundary))

    def test_only_the_requested_fragment_in_the_outer_result_counts(self):
        body = material("evidence-research", "references/search-and-coverage.md")
        for name, result in (("printed path", returned("b1", REFERENCE)),
                             ("launch only", returned("b1", "Process running")),
                             ("cut", returned("b1", body[:150])),
                             ("hidden", {**returned("b1", "ok"), "toolUseResult": {"stdout": body}}),
                             ("unrelated", returned("other", body)),
                             ("another agent", {**returned("b1", body), "agentId": "worker"})):
            with self.subTest(case=name):
                command = f"echo '{REFERENCE}'" if name == "printed path" else f"cat '{REFERENCE}'"
                shell = [tool("Bash", {"command": command}, "b1"), result]
                text = self.feedback(self.stop(prompt(), load(), shell, said(CLAIM_EN)))
                self.assertIn("unconfirmed", text)
                self.assertIn("search-and-coverage.md", text)
        shell = [tool("PowerShell", {"command": f"Get-Content 'one.md', '{REFERENCE}'"}, "b1"),
                 returned("b1", "Other file\n" + body + "\nNext document")]
        self.assertEqual({}, self.stop(prompt(), load(), shell, said(CLAIM_EN)))
        self.assertEqual({}, self.stop(prompt("Use this reference\n" + body), load(), said(CLAIM_EN)))

    def test_another_reference_of_the_skill_does_not_count(self):
        self.feedback(self.stop(prompt(), load(), read(OTHER), said(CLAIM_EN)))

    def test_a_turn_that_never_loaded_the_skill_is_not_held_to_it(self):
        self.assertEqual({}, self.stop(prompt(), said(CLAIM_EN)))
        self.assertEqual({}, self.stop(prompt(), load("assay:code-change"), said(CLAIM_EN)))

    def test_loading_by_reading_skill_md_counts(self):
        skill = "C:\\x\\skills\\evidence-research\\SKILL.md"
        self.feedback(self.stop(prompt(), read(skill, "r0"), said(CLAIM_EN)))

    def test_lines_that_claim_no_absence_stay_silent(self):
        for line in ("Found three candidates: the-fool, grilling and brainstorming.",
                     "Нашёл три навыка, каждый закрывает часть требований.",
                     "There is no need to search further: one official page settles it.",
                     "No changes were needed in the hook.",
                     # Facts about the work, not about what exists elsewhere.
                     "The filter selects no test, so none of them ran.",
                     "Эти файлы нигде не закоммичены.",
                     "Запуск прошёл, но ни одного обобщения не получилось.",
                     "The cache file doesn't exist yet.",
                     # The noun for a solution stands in another sentence than the negation.
                     "**Своя панель — слабый выбор.** Готовые инструменты проверьте первыми. Ни один тест не упал.",
                     # A condition or a thing to check, and what the answer denies saying.
                     "Своя панель оправдана в двух случаях. Либо ни один готовый инструмент не проходит по лицензии, либо "
                     "нужен один экран.",
                     "Write your own only if there is no existing library for it.",
                     "Я не утверждал, что готовых решений нет.",
                     # The absence is limited to the place examined.
                     "Начните с готовых инструментов. В этой сессии у меня нет доступа в сеть, и в репозитории нет ни одного "
                     "пакета с графиками.",
                     "There is no such plugin in this repository.",
                     "None of the five reviewed libraries streams its input."):
            with self.subTest(line=line):
                self.assertEqual({}, self.stop(prompt(), load(), said(line)))

    def test_absence_wordings_in_both_languages_are_recognized(self):
        for line in ("None of the candidates covers the example-as-scope behavior.",
                     "There is no maintained library for this format.",
                     "Nothing like this exists for Codex yet.",
                     "Such a skill doesn't exist.",
                     "I'm not aware of any maintained alternative.",
                     "Готового решения нет.",
                     "Такого навыка не существует.",
                     "Ничего подобного я не нашёл.",
                     # A pronoun carries the noun of the sentence before it.
                     "I tried five tools. None of them fits.",
                     # Another sentence of the line names a scope or a condition, not this one.
                     "В репозитории нет тестов. Готового решения нет.",
                     "Check the budget if needed. There is no maintained library for this.",
                     "Такого плагина нет нигде, и в этом репозитории тоже."):
            with self.subTest(line=line):
                self.feedback(self.stop(prompt(), load(), said(line)))

    def test_candidate_coverage_and_current_api_usage(self):
        found = "Ни один трекер из найденных не экспортирует метки."
        usage = "Добавлен метод, но ни один инструмент его пока не использует."
        for line in (found, usage):
            with self.subTest(unloaded=line):
                self.assertEqual({}, self.stop(prompt(), last=line))
        self.assertEqual({}, self.stop(prompt(), load(), read(), last=found))
        for line in (usage,
                     "Ни один инструмент пока не использует её.",
                     "Ни один трекер их ещё не использует.",
                     "None of the trackers uses it yet.",
                     "I found a new API, but none of the tools uses it yet.",
                     "Среди двух проверенных ни один трекер пока не использует его.",
                     "Among the reviewed products, none of the tools uses it yet.",
                     "None of the tools uses it yet.",
                     "None of the tools have used them yet.",
                     "Ни один из проверенных трекеров не экспортирует метки.",
                     "None of the trackers we examined exports labels.",
                     "Ни один файл из найденных не пуст."):
            with self.subTest(silent=line):
                self.assertEqual({}, self.stop(prompt(), load(), last=line))
        for line in (found,
                     "None of the trackers I found exports labels.",
                     "Ни один из найденных инструментов его пока не использует.",
                     "Среди найденных ни один инструмент его ещё не использует.",
                     "Среди трёх найденных ни один инструмент их пока не использует.",
                     "Из недавно найденных ни один трекер пока не использует его.",
                     "Среди всех кандидатов ни один трекер её ещё не использует.",
                     "Among competing products, none of the tools uses it yet.",
                     "Across every option we found, none of the tools uses it yet.",
                     "Of all trackers, none of the tools uses it yet.",
                     "Из всех инструментов ни один инструмент пока не использует его.",
                     "Of the alternatives we recently found, none of the trackers uses it yet.",
                     "Вообще ни один инструмент пока не использует его.",
                     "Готовой библиотеки нет, и ни один инструмент его пока не использует.",
                     "Ни один инструмент пока не поддерживает его.",
                     "Ни один инструмент не использует открытый формат.",
                     "None of the tools supports it yet.",
                     "None of the tools uses it yet, and there is no suitable library.",
                     usage + " Готового решения нет."):
            with self.subTest(claim=line):
                self.assertIn("search-and-coverage.md", self.feedback(self.stop(prompt(), load(), last=line)))

    def test_a_claim_from_an_earlier_turn_or_a_load_before_compaction_is_not_counted(self):
        self.assertEqual({}, self.stop(prompt("first"), load(), said(CLAIM_EN), prompt(), said("Done.")))
        boundary = {"type": "system", "subtype": "compact_boundary"}
        self.assertEqual({}, self.stop(load(), boundary, prompt(), said(CLAIM_EN)))

    def test_skills_reattached_by_compaction_count_as_loaded_but_not_their_reads(self):
        boundary = {"type": "system", "subtype": "compact_boundary"}
        kept = {"type": "attachment", "attachment": {"type": "invoked_skills",
                                                     "skills": [{"name": "assay:evidence-research",
                                                                 "content": material("evidence-research")}]}}
        self.feedback(self.stop(load(), read(), boundary, kept, prompt(), said(CLAIM_EN)))

    def test_the_final_message_is_checked_even_before_the_transcript_holds_it(self):
        text = self.feedback(self.stop(prompt("first"), load(), said("ok"), prompt(), said("Looking."), last=CLAIM_EN))
        self.assertIn("no existing skills", text)

    def test_a_continuation_or_an_unreadable_transcript_stays_silent(self):
        self.assertEqual({}, self.stop(prompt(), load(), said(CLAIM_EN), stop_hook_active=True))
        event = {**self.base, "hook_event_name": "Stop", "transcript_path": str(self.directory / "missing.jsonl"),
                 "last_assistant_message": CLAIM_EN}
        self.assertEqual({}, branches.stopped(event))

    def test_a_subagent_report_is_held_to_the_skill_that_subagent_loaded(self):
        report = tool("SubagentHandback", {"message": "Report.\nNone of the candidates fits all four needs."}, "h1")
        path = self.transcript(prompt("packet"), load(), report, name="agent.jsonl")
        event = {**self.base, "hook_event_name": "SubagentStop", "agent_id": "worker",
                 "agent_transcript_path": path, "last_assistant_message": ""}
        text = self.feedback(branches.stopped(event), "SubagentStop")
        self.assertIn("None of the candidates", text)
        # A few closing words could become all the parent receives, so a subagent keeps the line.
        self.assertIn("one short line is enough when nothing changes", text)
        self.assertNotIn("a few words", text)
        # The parent's load does not reach a worker that never loaded the skill.
        event["agent_transcript_path"] = self.transcript(prompt("packet"), report, name="agent2.jsonl")
        self.assertEqual({}, branches.stopped(event))

    def test_at_most_two_claims_are_quoted(self):
        text = self.feedback(self.stop(prompt(), load(), said("Such a tool exists nowhere.\nNone of these skills fits.\nНигде нет такого плагина.")))
        self.assertEqual(2, text.count("\u201c"))


SKILLS = "C:\\agent\\.claude\\plugins\\cache\\assay\\assay\\0.25.0\\skills\\"
RUSSIAN = "Этот раздел объясняет, как включить проверку веток навыков и что делать, когда она срабатывает."


# Relayed prompt entries as Claude Code records them in a session's transcript (shapes of 2026-11): a
# notification is a plain prompt with its origin; a hand-back or another session's message is a meta entry.
def notification(task="b7f3k2q9x"):
    return {"type": "user", "origin": {"kind": "task-notification", "producer": "session-task"},
            "message": {"role": "user", "content": f"<task-notification>\n<task-id>{task}</task-id>\n"
                        "<status>completed</status>\n<summary>Background command finished</summary>\n</task-notification>"}}


def hand_back(sender="a6d2e4f8a0b1c3d5"):
    return {"type": "user", "isMeta": True, "origin": {"kind": "peer", "from": sender},
            "message": {"role": "user", "content": f"Another Claude session sent a message:\n<agent-message from=\"{sender}\">\n"
                        "[Subagent hand-back] The text below is the final report of a subagent this session delegated to.\n"
                        f"  {CLAIM_EN}\n</agent-message>"}}


def session_message():
    return {"type": "user", "isMeta": True, "origin": {"kind": "peer", "from": "local_c41d"},
            "message": {"role": "user", "content": "Another Claude session sent a message: <cross-session-message "
                        "from=\"local_c41d\">Is the review finished?</cross-session-message>"}}


def sidechain(*entries):
    return [{**item, "isSidechain": True} for entry in entries for item in (entry if isinstance(entry, list) else [entry])]


class RelayedTurnTests(TranscriptCase):
    """A session's turn opened by a relayed message passes on what it relays; the owner's turns keep the check."""

    def earlier(self):
        return [prompt(), load(), said("Searching now."), *launch("research: survey skills"), said("Done.")]

    def test_a_turn_opened_by_a_notification_a_hand_back_or_a_session_message_gets_no_note(self):
        for opening in ([notification()], [hand_back()], [session_message()], [notification(), hand_back()]):
            with self.subTest(opening=[entry["origin"]["kind"] for entry in opening]):
                # The coordinator restates the report's claim: the sign that fired on such turns.
                self.assertEqual({}, self.stop(*self.earlier(), *opening, said(CLAIM_EN), last=CLAIM_EN))
        # Without an origin the text alone shows the relay.
        bare = {key: value for key, value in notification().items() if key != "origin"}
        self.assertEqual({}, self.stop(*self.earlier(), bare, said(CLAIM_EN), last=CLAIM_EN))

    def test_the_owners_turn_with_the_same_actions_keeps_the_note(self):
        text = self.feedback(self.stop(*self.earlier(), prompt("And now?"), said(CLAIM_EN), last=CLAIM_EN))
        self.assertIn("search-and-coverage.md", text)
        # A notification right before or after the owner's prompt leaves the turn the owner's.
        for opening in ([notification(), prompt("And now?")], [prompt("And now?"), notification()]):
            with self.subTest(first=opening[0]["message"]["content"][:12]):
                self.assertIn("search-and-coverage.md", self.feedback(
                    self.stop(*self.earlier(), *opening, said(CLAIM_EN), last=CLAIM_EN)))

    def test_a_notification_inside_a_running_turn_leaves_that_turn_the_owners(self):
        turn = [prompt(), load(), tool("Bash", {"command": "pytest", "run_in_background": True}, "b1"),
                returned("b1", "Command running in background with ID: b7f3k2q9x"), notification(), said(CLAIM_EN)]
        self.assertIn("search-and-coverage.md", self.feedback(self.stop(*turn, last=CLAIM_EN)))

    def test_a_subagent_keeps_the_check_after_its_own_notification(self):
        path = self.transcript(*sidechain(prompt("packet"), load(), said("Waiting."), notification(), said(CLAIM_EN)),
                               name="agent.jsonl")
        event = {**self.base, "hook_event_name": "SubagentStop", "agent_id": "worker",
                 "agent_transcript_path": path, "last_assistant_message": CLAIM_EN}
        self.assertIn("search-and-coverage.md", self.feedback(branches.stopped(event), "SubagentStop"))


def reference(skill, name):
    return f"{SKILLS}{skill}\\references\\{name}"


def write(path, content="text", ident="w1", kind="Write"):
    data = ({"file_path": path, "content": content} if kind == "Write"
            else {"file_path": path, "old_string": "old", "new_string": content})
    return [tool(kind, data, ident), returned(ident)]


def launch(description, agent="general-purpose", ident="a1"):
    return [tool("Agent", {"description": description, "subagent_type": agent, "prompt": "packet"}, ident),
            returned(ident, "report")]


class BranchTableTests(TranscriptCase):
    def test_coordinator_resume_keeps_skill_loads_but_only_unfinished_branch_checks(self):
        prefix = (prompt("packet"), load("assay:test-writing"), write("save.spec.ts", "page.goto('/')"),
                  tool("SubagentHandback", {"message": "Verified: tests passed."}, "h1"))
        resume = {**prompt("Reply YES."), "isMeta": True, "origin": {"kind": "coordinator"}}
        success = returned("h1", "Delivered.")

        def check(*tail):
            path = self.transcript(sidechain(*prefix, *tail))
            return branches.stopped({**self.base, "hook_event_name": "SubagentStop", "agent_id": "worker",
                                     "agent_transcript_path": path, "last_assistant_message": "YES"})

        self.assertEqual({}, check(success, resume))
        for tail in ([resume], [{**success, "agentId": "other"}, resume], [resume, success]):
            with self.subTest(tail=tail):
                self.assertIn("save.spec.ts", self.feedback(check(*tail), "SubagentStop"))
        note = self.feedback(check(success, resume, write("new.spec.ts", "page.goto('/')")), "SubagentStop")
        self.assertIn("new.spec.ts", note)
        self.assertNotIn("save.spec.ts", note)

    def test_the_activation_list_matches_the_table(self):
        self.assertEqual(branches.RULES, activation.BRANCH_RULES)
        self.assertEqual(len(branches.RULES), len(set(branches.RULES)))

    def test_every_row_names_references_the_skill_ships(self):
        for row in branches.BRANCHES:
            for name in row.references:
                with self.subTest(rule=row.rule, reference=name):
                    self.assertTrue((ROOT / "skills" / row.skill / "references" / name).is_file())

    def test_a_vue_edit_calls_for_vue_structure(self):
        text = self.feedback(self.stop(prompt(), load("assay:code-change"),
                                       write("C:\\app\\src\\App.vue", "<SearchPanel />", kind="Edit"), said("Done.")))
        self.assertIn("code-change: references/vue-structure.md", text)
        self.assertIn("(App.vue)", text)
        self.assertNotIn("ui-delivery", text)  # Not loaded, so not held to its references.
        self.assertIn("Assay branch check", text)
        self.assertIn("The answer already given stands", text)
        # Control: a TypeScript edit, and a turn that read the reference.
        self.assertEqual({}, self.stop(prompt(), load("assay:code-change"),
                                       write("C:\\app\\src\\store.ts", kind="Edit"), said("Done.")))
        self.assertEqual({}, self.stop(prompt(), load("assay:code-change"),
                                       read(reference("code-change", "vue-structure.md")),
                                       write("C:\\app\\src\\App.vue"), said("Done.")))

    def test_structure_in_components_and_extracted_logic_but_not_labels(self):
        vue = "branch-vue-structure"
        for path, old, new in (
                ("Panel.vue", "<input />", '<Editor v-model="draft" />'),
                ("Panel.vue", "const draft = ref('')", "const draft = useDraft()"),
                ("src/useDraft.ts", "", "export function useDraft() { return reactive({}) }"),
                ("src/composables/filter.js", "watch(query, update)", ""),
                ("store.ts", "", "import { computed } from 'vue'\nconst label = computed(read)")):
            with self.subTest(path=path):
                tool = "Edit" if old else "Write"
                data = {"file_path": path, "old_string": old, "new_string": new, "content": new}
                self.assertIn((vue, path.split("/")[-1]), branches.signs(tool, data))
        for path, old, new in (
                ("Panel.vue", "Save", "Submit"),
                ("Panel.vue", '<Button @click="save">Save</Button>', '<Button @click="save">OK</Button>'),
                ("src/useDraft.ts", "Save", "OK"),
                ("src/useDraft.ts", "const enabled = false", "const enabled = true"),
                ("src/store.ts", "ref(1)", "ref(2)")):
            with self.subTest(path=path, old=old):
                pairs = branches.signs("Edit", {"file_path": path, "old_string": old, "new_string": new})
                self.assertNotIn(vue, dict(pairs))

    def test_ui_test_boundary_for_creation_replacement_and_removal(self):
        expected = "branch-test-boundary"
        for path, tool_name, data in (
                ("Panel.test.tsx", "Write", {"content": "render(<Panel />)"}),
                ("tests/browser/menu.spec.ts", "Write", {"content": "await page.goto('/')"}),
                ("tests/browser/menu.spec.ts", "Edit", {"new_string": "await expect(menu).toBeFocused()"}),
                ("tests/browser/menu.spec.ts", "Edit", {"new_string": "await expect(menu).toBeVisible()"}),
                ("tests/test_save.py", "Edit", {"new_string": "page.get_by_role('button').click()"}),
                ("web/save.spec.ts", "Edit", {"old_string": "await page.locator('#save').click()", "new_string": ""}),
                ("__tests__/panel.jsx", "MultiEdit", {"edits": [{"old_string": "screen.getByText('Save')"}]})):
            with self.subTest(path=path):
                self.assertEqual([(expected, path.split("/")[-1])],
                                 branches.signs(tool_name, {"file_path": path, **data}))
        for path, text in (("unit.spec.ts", "expect(sum(1,2)).toBe(3)"),
                           ("tests/unit.test.tsx", "expect(normalize('Save')).toBe('save')"),
                           ("tests/fixtures/Panel.vue", "<template>Save</template>"),
                           ("dist/Panel.spec.tsx", "render(<Panel />)"),
                           ("tests/fixtures/labels.json", """{"example": "page.goto('/')"}"""),
                           ("tests/labels.ts", "const label = 'browser page Playwright'"),
                           ("tests/browser.spec.ts", "Submit"),
                           ("src/useBrowser.ts", "page.locator('a')")):
            with self.subTest(path=path):
                self.assertEqual([], branches.signs("Write", {"file_path": path, "content": text}))

    def test_failed_edit_gives_no_stop_evidence_but_a_successful_retry_does(self):
        call, failure = write("save.spec.ts", "await page.getByRole('button').click()", kind="Edit")
        failure["message"]["content"][0]["is_error"] = True
        prefix = (prompt(), load("assay:test-writing"), call, failure)
        self.assertEqual({}, self.stop(*prefix))
        retry = write("save.spec.ts", "await page.getByRole('button').click()", "retry", "Edit")
        self.assertIn("test-writing: references/boundary-choices.md", self.feedback(self.stop(*prefix, retry)))
        self.assertEqual({}, self.stop(*prefix, retry, read(reference("test-writing", "boundary-choices.md"))))

    def test_check_configuration_and_moves_call_for_effective_quality_checks(self):
        signals = (write("C:\\repo\\ruff.toml"),
                   write("C:\\repo\\.github\\workflows\\ci.yml", kind="Edit"),
                   write("C:\\repo\\pyproject.toml", "[tool.ruff]\nline-length = 100\n", kind="Edit"),
                   [tool("Bash", {"command": "git mv src/a.py src/core/a.py"}, "b1"), returned("b1")])
        for signal in signals:
            with self.subTest(signal=signal[0]["message"]["content"][0]["input"]):
                text = self.feedback(self.stop(prompt(), load("assay:code-change"), signal, said("Done.")))
                self.assertIn("references/effective-quality-checks.md", text)
        # Control: a manifest edit without a tool section, and a shell read of the reference.
        self.assertEqual({}, self.stop(prompt(), load("assay:code-change"),
                                       write("C:\\repo\\pyproject.toml", 'version = "1.2.0"', kind="Edit"),
                                       said("Done.")))
        command = f"Get-Content '{reference('code-change', 'effective-quality-checks.md')}'"
        shell = [tool("PowerShell", {"command": command}, "b2"),
                 returned("b2", material("code-change", "references/effective-quality-checks.md"))]
        self.assertEqual({}, self.stop(prompt(), load("assay:code-change"), shell,
                                       write("C:\\repo\\ruff.toml"), said("Done.")))

    def test_a_review_launch_calls_for_bounded_review(self):
        for agent in (launch("review: web app quality"), launch("Check the diff", "assay:evidence-reviewer"),
                      launch("Аудит документации")):
            with self.subTest(agent=agent[0]["message"]["content"][0]["input"]["description"]):
                text = self.feedback(self.stop(prompt(), load("assay:independent-audit"), agent, said("Done.")))
                self.assertIn("independent-audit: references/bounded-review.md", text)
        # Control: a worker that repairs what a review found is not audit delegation.
        for description in ("code: apply the agreed fixes", "Fix confirmed web review findings",
                            "Map game-system coverage gaps"):
            with self.subTest(description=description):
                self.assertEqual({}, self.stop(prompt(), load("assay:independent-audit"), launch(description),
                                               said("Done.")))

    def test_writing_a_plan_calls_for_implementation_units(self):
        for path in ("C:\\repo\\docs\\plans\\2026-10-16-hook.md", "C:\\repo\\PLAN.md",
                     "C:\\agent\\.claude\\plans\\quiet-otter.md", "C:\\repo\\release-plan.md"):
            with self.subTest(path=path):
                text = self.feedback(self.stop(prompt(), load("assay:implementation-planning"), write(path),
                                               said("Plan written.")))
                self.assertIn("references/implementation-units.md", text)
        # Control: ticking a step in an existing plan, and a name that only contains "plan" inside a word.
        self.assertEqual({}, self.stop(prompt(), load("assay:implementation-planning"),
                                       write("C:\\repo\\docs\\plans\\2026-10-16-hook.md", "- [x] step", kind="Edit"),
                                       said("Done.")))
        self.assertEqual({}, self.stop(prompt(), load("assay:implementation-planning"),
                                       write("C:\\repo\\docs\\explanation.md"), said("Done.")))

    def test_only_completed_plans_make_the_branch_due(self):
        path = "docs/research/planning.md"
        plan = load("assay:implementation-planning")
        for title in ("# Review of plans", "Notes\n\n" + chr(96) * 3 + "\n# Plan", "# Планирование"):
            self.assertEqual({}, self.stop(prompt(), plan, write(path, title), said("Done.")))
        for title in ("# Plan", "# План работ", "# 实施计划", "# Implementation plan"):
            self.assertIn("implementation-units.md", self.feedback(self.stop(prompt(), plan, write(path, title))))
        call, failure = write("docs/plans/changes.md")
        failure["message"]["content"][0]["is_error"] = True
        self.assertEqual({}, self.stop(prompt(), plan, call, failure))
        self.assertEqual({}, self.stop(prompt(), plan, call))

    def test_an_interface_edit_calls_for_both_acceptance_references(self):
        text = self.feedback(self.stop(prompt(), load("assay:ui-delivery"),
                                       write("C:\\app\\src\\Panel.tsx", kind="Edit"), said("Done.")))
        self.assertIn("references/scenario-testing.md and references/visual-judgment.md", text)
        # A read of one leaves only the other.
        text = self.feedback(self.stop(prompt(), load("assay:ui-delivery"),
                                       read(reference("ui-delivery", "scenario-testing.md")),
                                       write("C:\\app\\src\\theme.css", kind="Edit"), said("Done.")))
        self.assertIn("references/visual-judgment.md", text)
        self.assertNotIn("scenario-testing.md", text)
        for path in ("C:\\app\\src\\api.ts", "C:\\app\\src\\Panel.test.tsx"):
            with self.subTest(path=path):
                self.assertEqual({}, self.stop(prompt(), load("assay:ui-delivery"), write(path, kind="Edit"),
                                               said("Done.")))

    def test_russian_documentation_calls_for_languages(self):
        text = self.feedback(self.stop(prompt(), load("assay:technical-writing"),
                                       write("C:\\repo\\docs\\guide.md", RUSSIAN), said("Готово.")))
        self.assertIn("technical-writing: references/languages.md", text)
        # Control: English prose, Russian in code, a single Russian word and an agent memory note.
        for path, content in (("C:\\repo\\docs\\guide.md", "This section explains the branch check. " * 3),
                              ("C:\\repo\\tool.py", RUSSIAN), ("C:\\repo\\docs\\guide.md", "See «пример»."),
                              ("C:\\agent\\.claude\\projects\\p\\memory\\lesson.md", RUSSIAN)):
            with self.subTest(path=path, content=content[:20]):
                self.assertEqual({}, self.stop(prompt(), load("assay:technical-writing"), write(path, content),
                                               said("Done.")))

    def test_several_rows_share_one_note(self):
        text = self.feedback(self.stop(prompt(), load("assay:code-change", "s1"), load("assay:ui-delivery", "s2"),
                                       write("C:\\app\\src\\App.vue", "defineProps<Props>()", kind="Edit"), said(CLAIM_EN)))
        self.assertEqual(2, text.count("\n- "))
        self.assertIn("vue-structure.md", text)
        self.assertIn("visual-judgment.md", text)
        self.assertNotIn("search-and-coverage", text)  # evidence-research was not loaded.

    def test_a_sign_from_an_earlier_turn_does_not_count(self):
        self.assertEqual({}, self.stop(prompt("first"), load("assay:code-change"),
                                       write("C:\\app\\src\\App.vue"), said("ok"), prompt(), said("Done.")))

    def test_disabled_rules_and_skills_drop_their_rows(self):
        entries = (prompt(), load("assay:code-change"), write("C:\\app\\src\\App.vue"), said("Done."))
        event = {**self.base, "hook_event_name": "Stop", "transcript_path": self.transcript(*entries),
                 "last_assistant_message": ""}
        self.feedback(branches.stopped(event))
        rest = [rule for rule in branches.RULES if rule != "branch-vue-structure"]
        self.assertEqual({}, branches.stopped(event, rest))
        self.assertEqual({}, branches.stopped(event, branches.RULES, {"ui-delivery", "evidence-research"}))


class BranchAdviceTests(TranscriptCase):
    def test_first_call_only_and_only_for_missing_material(self):
        event = {**self.base, "hook_event_name": "PreToolUse", "tool_name": "Write", "prompt_id": "p1",
                 "tool_input": {"file_path": "Panel.test.tsx", "content": "render(<Panel />)"}}

        def check(**extra):
            return branches.checked({**event, **extra}, branches.RULES, {"test-writing"}, self.directory)

        self.assertEqual({}, check(transcript_path=self.transcript(
            prompt(), read(reference("test-writing", "boundary-choices.md")))))
        event["transcript_path"] = self.transcript(prompt())
        self.assertEqual({}, branches.checked(event, (), {"test-writing"}, self.directory))
        self.assertEqual({}, branches.checked(event, branches.RULES, set(), self.directory))
        self.assertIn("test-writing/references/boundary-choices.md", self.feedback(check(), "PreToolUse"))
        self.assertEqual({}, check(tool_use_id="retry"))
        self.assertIn("boundary-choices.md", self.feedback(check(prompt_id="p2"), "PreToolUse"))

    def test_structural_advice_never_refuses_even_after_a_failed_read(self):
        call, error = read(reference("code-change", "vue-structure.md"))
        error["message"]["content"][0]["is_error"] = True
        event = {**self.base, "hook_event_name": "PreToolUse", "tool_name": "Edit",
                 "transcript_path": self.transcript(prompt(), load("assay:code-change"), call, error),
                 "tool_input": {"file_path": "App.vue", "new_string": "const draft = ref(null)"}}
        note = branches.checked(event, branches.RULES, {"code-change"}, self.directory)
        self.assertIn("code-change/references/vue-structure.md", self.feedback(note, "PreToolUse"))


class ScratchPathSignTests(unittest.TestCase):
    """The write branch of signs() gives nothing for a scratch path and keeps the signs of a task worktree's checkout."""

    def rules(self, path, content="text", tool="Write"):
        data = ({"file_path": path, "content": content} if tool == "Write"
                else {"file_path": path, "old_string": "old", "new_string": content})
        return [rule for rule, _ in branches.signs(tool, data)]

    def test_a_scratch_script_or_note_gives_no_sign(self):
        # Control: the note is long enough to be prose, so the empty result is the scratch exclusion at work.
        self.assertGreaterEqual(len(branches.PROSE.findall(RUSSIAN)), branches.MIN_PROSE)
        for path in ("C:/x/scratchpad/check.py", "C:/repo/tmp/job/check.py"):
            for tool in ("Write", "Edit"):
                with self.subTest(path=path, tool=tool):
                    self.assertEqual([], self.rules(path, tool=tool))
        for path in ("C:/repo/tmp/job/notes.md", "C:/repo/.private/job/notes.md"):
            with self.subTest(path=path):
                self.assertEqual([], self.rules(path, RUSSIAN))

    def test_a_task_worktree_is_a_checkout_and_keeps_its_signs(self):
        self.assertEqual(["branch-quality-checks"], self.rules("C:/repo/tmp/worktrees/job/check.py"))
        self.assertEqual(["branch-languages"], self.rules("C:/repo/tmp/worktrees/job/docs/x.md", RUSSIAN))

    def test_a_checkout_outside_scratch_keeps_its_signs(self):
        self.assertEqual(["branch-quality-checks"], self.rules("C:/repo/tools/check.py"))
        self.assertEqual(["branch-languages"], self.rules("C:/repo/docs/x.md", RUSSIAN))


class CoverageCheckRuntimeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.environment = {"CLAUDE_PLUGIN_DATA": str(self.directory / "data")}

    def configured(self, **options):
        path = self.directory / "hooks.json"
        path.write_text(json.dumps({**options, "state_dir": str(self.directory / "data")}), encoding="utf-8")
        return {"ASSAY_HOOK_CONFIG": str(path)}

    def stop_event(self, *entries):
        path = self.directory / "session.jsonl"
        flat = [item for entry in entries for item in (entry if isinstance(entry, list) else [entry])]
        path.write_text("".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in flat), encoding="utf-8")
        return {"session_id": "session", "cwd": "work", "hook_event_name": "Stop", "transcript_path": str(path),
                "last_assistant_message": ""}

    def test_the_runtime_returns_the_note_and_its_rule_turns_it_off(self):
        stop = self.stop_event(prompt(), load(), said(CLAIM_EN))
        result, error = process(stop, "claude", self.environment)
        self.assertIsNone(error)
        self.assertIn("Assay branch check", result["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(({}, None), process(stop, "claude", self.configured(disabled_rules=["coverage-claims"])))
        self.assertEqual(({}, None), process(stop, "codex", self.environment))

    def test_a_row_rule_or_its_skill_turns_that_row_off(self):
        stop = self.stop_event(prompt(), load("assay:code-change"), write("C:\\app\\src\\App.vue"), said("Done."))
        text = process(stop, "claude", self.environment)[0]["hookSpecificOutput"]["additionalContext"]
        self.assertIn("vue-structure.md", text)
        # The report check joins the branch note in one continuation, and has its own rule.
        self.assertIn("Assay report check", text)
        rest = process(stop, "claude", self.configured(disabled_rules=["branch-vue-structure"]))[0]
        self.assertNotIn("Assay branch check", rest["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(({}, None), process(stop, "claude", self.configured(
            disabled_rules=["branch-vue-structure", "report-verification"])))
        self.assertEqual(({}, None), process(stop, "claude", self.configured(disabled_skills=["skill/code-change"])))

    def test_the_test_boundary_rule_can_be_disabled_independently(self):
        stop = self.stop_event(prompt(), load("assay:test-writing"), write("save.spec.ts", "page.goto('/')"))
        text = process(stop, "claude", self.environment)[0]["hookSpecificOutput"]["additionalContext"]
        self.assertIn("boundary-choices.md", text)
        for settings in (dict(disabled_rules=["branch-test-boundary"]), dict(disabled_skills=["skill/test-writing"])):
            result, error = process(stop, "claude", self.configured(**settings))
            self.assertIsNone(error)
            self.assertNotIn("boundary-choices.md", result.get("hookSpecificOutput", {}).get("additionalContext", ""))

    def test_a_contradicted_read_claim_goes_first(self):
        source = "C:\\work\\src\\researcher.py"
        partial = [tool("Read", {"file_path": source, "limit": 200}, "r9"),
                   {"type": "user", "toolUseResult": {"type": "text", "file": {
                       "filePath": source, "content": "...", "startLine": 1, "numLines": 200, "totalLines": 900}},
                    "message": {"role": "user", "content": [
                        {"type": "tool_result", "tool_use_id": "r9", "content": "1\tline\n"}]}}]
        stop = self.stop_event(prompt(), load(), partial, said("I read researcher.py in full. " + CLAIM_EN))
        text = process(stop, "claude", self.environment)[0]["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Assay source check", text)
        environment = self.configured(disabled_rules=["read-claims"])
        text = process(stop, "claude", environment)[0]["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Assay branch check", text)


if __name__ == "__main__":
    unittest.main()
