"""Point a Claude agent at a loaded skill's reference whose reading condition its own turn visibly met.

Each row of BRANCHES pairs a reference with the condition its SKILL.md names
for reading it and a sign of that condition in the turn's own actions or words:
a component split for code-change's Vue structure, a plan file written for
implementation-planning's units, a line saying that nothing qualifies for
evidence-research's coverage reference. On Stop or SubagentStop, when a sign
appears in this turn, the session or subagent loaded the skill since the latest
compaction and the reference's delivery is unconfirmed, the turn continues
once with one note naming every such reference. PreToolUse advice on proposed
writes has a separate bounded reminder key. Neither check blocks a tool call.
A condition the transcript cannot show, such as
whether a comparison is consequential, has no row; a write made through a shell
command is not seen. It reads the transcript tail the skill gate reads. A
session's turn opened by a relayed message, a task notification or another
session's or agent's message, gets no note: such turns mostly pass on a report.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
import time

from .midturn import _path
from .predicates import (INTERFACE, MANIFEST, QUALITY, SEPARATOR, SOURCE, TEST, TEST_CLASS, WRITES,
                         page_reader, test_file)
from .receipts import Reads
from .scratch import is_scratch
from .skill_gate import HANDBACK, UNCHANGED, _prompt, _relayed_entry, _scoped_entries, _tool_result, delivered_report
from .sources import SENTENCE, _first


@dataclass(frozen=True)
class Branch:
    rule: str  # The ID that disabled_rules turns off.
    skill: str
    references: tuple
    condition: str  # The reading condition, as SKILL.md names it.
    sign: str  # What this turn did, completed by its evidence.
    advice: str = ""


COVERAGE = "coverage-claims"
BRANCHES = (
    Branch(COVERAGE, "evidence-research", ("search-and-coverage.md",),
           "a landscape or a claim of completeness", "says something is absent or that none qualifies"),
    Branch("branch-vue-structure", "code-change", ("vue-structure.md",),
           "Vue components, reactive state or composables", "edited",
           "For a Vue split, check which part owns the state and how the parts communicate."),
    Branch("branch-quality-checks", "code-change", ("effective-quality-checks.md",),
           "quality-tool changes, relocated files or claims that checks enforce a rule",
           "changed check configuration or moved files",
           "For a change to checks, verify that a known violation still fails and a valid case still passes."),
    Branch("branch-bounded-review", "independent-audit", ("bounded-review.md",),
           "authorized audit delegation", "launched a review agent"),
    Branch("branch-implementation-units", "implementation-planning", ("implementation-units.md",),
           "multi-unit decomposition, shared interfaces or meaningful acceptance", "wrote a plan"),
    Branch("branch-ui-acceptance", "ui-delivery", ("scenario-testing.md", "visual-judgment.md"),
           "acceptance evidence after the last write and judging the composed result", "edited interface files"),
    Branch("branch-test-boundary", "test-writing", ("boundary-choices.md",),
           "UI tests", "edited a UI test",
           "For a UI test, check which user behavior it protects and what failure it would catch."),
    Branch("branch-languages", "technical-writing", ("languages.md",),
           "prose in Russian, English or Chinese", "wrote documentation in Russian or Chinese"),
)
RULES = tuple(row.rule for row in BRANCHES)

SHELLS = frozenset({"Bash", "PowerShell"})
AGENTS = frozenset({"Agent", "Task"})
MAX_ITEMS = 2
MAX_LINE = 2_000
MAX_QUOTE = 160
MAX_TEXT = 65_536
# Enough Cyrillic or Chinese characters to be prose rather than a quoted word.
MIN_PROSE = 40
# A sentence saying that no solution exists or that none qualifies, in English or Russian. A
# claim about the landscape names what is absent; "no test selected", "committed nowhere"
# and "none of them ran" are facts about the work, so a common negation needs that noun.
SOLUTION = re.compile(
    r"\b(?:skills?|tools?|trackers?|solutions?|librar(?:y|ies)|packages?|plugins?|mods?|extensions?|alternatives?"
    r"|implementations?|projects?|products?|frameworks?|services?|options?|candidates?|utilit(?:y|ies)|apps?)\b"
    r"|навык|инструмент|решени|библиотек|пакет|плагин|\bмод(?:а|ы|ов)?\b|расширени|аналог|альтернатив|реализаци"
    r"|проект|продукт|фреймворк|сервис|вариант|кандидат|утилит|приложени|\bтрекер\w*\b", re.I)
# Current use of a specific object can describe the work. Keep candidate lists and capability claims.
CURRENT_USE = re.compile(
    r"(?:\bни один (?:инструмент|трекер) (?:(?:его|е[её]|их) (?:пока|ещ[её]) не использует"
    r"|(?:пока|ещ[её]) не использует (?:его|е[её]|их))"
    r"|\bnone of the (?:tools|trackers) (?:uses? (?:it|them) yet|(?:has|have) used (?:it|them) yet))"
    r"(?=\s*[.!]?\s*$)", re.I)
CANDIDATE_SET = re.compile(
    r"\b(?:среди|найденных|из всех|кандидатов|альтернатив"
    r"|among|of (?:all|the|these|those)|candidates|alternatives|found(?! an?\b))\b", re.I)
ABSENCE = re.compile(
    r"\bnothing (?:like (?:this|that|it)|similar|comparable)\b|\bnot aware of any\b"
    r"|\bтакого нет\b|\bничего (?:подобного|похожего)|\bнет (?:ни )?(?:готов|существующ|подобн)"
    r"|\bготов\w* (?:[\w-]+ ){0,2}нет\b", re.I)
NEGATION = re.compile(
    r"\bno (?:existing|ready-made|off-the-shelf|such)\b|\bnone of (?:them|these|those|the)\b"
    r"|\b(?:does|do)(?:n't| not) (?:yet )?exist\b|\bnowhere\b|\bthere (?:is|are) no\b"
    r"|\bни од(?:ин|на|но|ного|ной)\b|\bнигде\b|\bне существу", re.I)
# A sentence that limits the absence to the place examined, unless it also says "nowhere". The tools
# someone found are no such place: "none of the skills I found" is how a fixed candidate list reads.
SCOPED = re.compile(
    r"\b(?:in|within|across) (?:(?:this|that|the|our|your|my|these|those) )?(?:\w+ )?"
    r"(?:repo(?:sitor(?:y|ies))?|worktree|checkout|codebase|session|sample|director(?:y|ies)|folder)\b"
    r"|\b(?:of|among) (?:the |these |those )?(?:\w+ ){0,2}(?:checked|examined|reviewed|inspected|searched)\b"
    r"|\b(?:that|which|places?|sources?) (?:I|we) (?:have )?(?:checked|examined|reviewed|inspected|searched)\b"
    r"|\bв (?:(?:это[мй]|наше[мй]|ваше[мй]|свое[мй]|текуще[мй]|самом) )?"
    r"(?:репозитори|рабоч\w+ копи|рабоч\w+ дерев|сесси|выборк|каталог|кодовой баз)"
    r"|\b(?:из|среди) (?:\w+ ){0,2}(?:проверенн|просмотренн|рассмотренн|изученн)"
    r"|\b(?:где|котор\w+|что) (?:я|мы) (?:провер|смотр|просмотр|рассмотр|изуч|искал)", re.I)
# What such a negation speaks of stands in the sentence before it: "I tried five tools. None of them fits."
ANAPHOR = re.compile(r"\bnone of (?:them|these|those)\b|\bни од(?:ин|на|но) (?:из них|не)\b", re.I)
EVERYWHERE = re.compile(r"\bnowhere\b|\banywhere\b|\bнигде\b|\bвообще\b", re.I)
# Before the negation: the absence is a condition, a thing to check, or what the sentence denies saying.
SUPPOSED = re.compile(
    r"\b(?:if|unless|whether|until|либо|если|пока|провер(?:ьте|ить|ки|ка|ю|им)|убедиться|убедитесь)\b"
    r"|\b(?:not|never|n['’]t) (?:\w+ )?(?:say|said|claim|claimed|mean|means|prove|proof)\b|n['’]t (?:say|claim|mean|prove)\b"
    r"|\bне (?:утвержда|говор|сказал|значит|означает|доказ)", re.I)
TOOL_SECTION = re.compile(r"^\s*\[(?:tool\.|tool:pytest\b|flake8\b|mypy\b|pycodestyle\b)", re.M)
MOVE = re.compile(r"\bgit\s+mv\b")
VUE = re.compile(r"\.vue$", re.I)
SCRIPT = re.compile(r"\.[cm]?[jt]sx?$", re.I)
COMPOSABLE = re.compile(r"(?:^|[\\/])(?:composables[\\/]|use[A-Z][\w-]*\.)")
VUE_IMPORT = re.compile(r"""\bfrom\s*['"]vue['"]""")
REACTIVITY = re.compile(
    r"\b(?:ref|shallowRef|computed|reactive|watch|watchEffect|onMounted|onUnmounted|provide|inject|"
    r"defineComponent|defineProps|defineEmits|defineModel|defineExpose)\s*(?:<|\()")
COMPONENT = re.compile(
    r"<(?:script|template|slot|component|[A-Z][\w.]*|[a-z]+-[\w-]+)\b|\buse[A-Z]\w*\s*\("
    r"""|(?:v-[\w:-]+|[@:][\w.-]+)\s*=\s*["'][^"'\n]*["']""")
UI_TEST = re.compile(
    r"""\bfrom\s+['"]?(?:@playwright/test|playwright\b|@testing-library/|@vue/test-utils|selenium\b)"""
    r"|\b(?:page\.(?:goto|locator|click|fill|waitForSelector|wait_for_selector|query_selector|screenshot)"
    r"|cy\.(?:visit|get|contains)|browser\.(?:new_page|newPage)|userEvent\.(?:click|type))\s*\("
    r"|\b(?:get|query|find)(?:All)?By(?:Role|Text|LabelText|TestId|PlaceholderText)\s*\("
    r"|\bget_by_(?:role|text|label|test_id|placeholder)\s*\(|\b(?:mount|shallowMount|render)\s*\(\s*<[A-Z]"
    r"|\b(?:mount|shallowMount)\s*\(\s*[A-Z]\w*"
    r"|\.(?:toBeVisible|toBeFocused|toHaveFocus|toBeInTheDocument|to_be_visible|to_be_focused)\s*\(")
# Plurals and a subject such as "planning" can name research about plans.
PLAN = re.compile(r"(?:^|[\\/])plans?[\\/][^\\/]+\.md$|(?:^|[\\/._-])plan(?:[._-][^\\/]*)?\.md$", re.I)
PLAN_SUBJECT = re.compile(r"(?:^|[\\/._-])plan(?:s|ning)(?:[._-][^\\/]*)?\.md$", re.I)
PLAN_TITLE = re.compile(r"#\s+(?:(?:implementation |delivery )?plan\b|план\b|(?:实施)?计划)", re.I)
DOCUMENT = re.compile(r"\.(?:md|mdx|markdown|rst)$", re.I)
# Agent memory notes are not documentation for a reader.
NOTES = re.compile(r"[\\/]memory[\\/][^\\/]+$|(?:^|[\\/])MEMORY\.md$", re.I)
PROSE = re.compile(r"[Ѐ-ӿ一-鿿]")
REVIEW = re.compile(r"\b(?:review|reviewer|audit|auditor)\b|ревью|аудит", re.I)
# A worker that fixes or implements review findings is not the review.
REPAIR = re.compile(r"\bfix|\bimplement|^code\b|исправ|реализ", re.I)
REVIEWER = re.compile(r"review|audit", re.I)


def _claims(line):
    """Whether a sentence of the line says outright that no solution exists or that none qualifies."""
    before = ""
    for sentence in SENTENCE.split(line[:MAX_LINE]):
        subject = before + sentence if ANAPHOR.search(sentence) else sentence
        before = sentence + " "
        absent = ABSENCE.search(sentence) or (SOLUTION.search(subject) and NEGATION.search(sentence))
        if not absent or SUPPOSED.search(sentence[:absent.start()]):
            continue
        if EVERYWHERE.search(sentence):
            return True
        if CURRENT_USE.match(sentence, absent.start()) and not CANDIDATE_SET.search(sentence, 0, absent.start()):
            continue
        if not SCOPED.search(sentence):
            return True
    return False


def _absent(text):
    return [line for line in text.splitlines() if _claims(line)] if isinstance(text, str) else []


def _written(tool, data, *, old=False):
    """Bounded text from one side of the proposed change."""
    field = "old_string" if old else "new_string"
    if tool == "MultiEdit":
        edits = data.get("edits") if isinstance(data.get("edits"), list) else []
        parts, remaining = [], MAX_TEXT
        for edit in edits:
            if isinstance(edit, dict) and isinstance(edit.get(field), str):
                parts.append(edit[field][:remaining])
                remaining -= len(parts[-1]) + 1
                if remaining <= 0:
                    break
        return "\n".join(parts)
    elif old:
        text = data.get(field) if tool == "Edit" else ""
    else:
        text = data.get({"Write": "content", "Edit": "new_string", "NotebookEdit": "new_source"}.get(tool, ""))
    return text[:MAX_TEXT] if isinstance(text, str) else ""


def _vue_change(path, old, new, tool):
    if VUE.search(path):
        # A whole component write has no before image. Edits can carry unchanged controls around a label.
        return (tool == "Write" or COMPONENT.findall(old) != COMPONENT.findall(new)
                or REACTIVITY.findall(old) != REACTIVITY.findall(new))
    if not SCRIPT.search(path):
        return False
    return (VUE_IMPORT.findall(old) != VUE_IMPORT.findall(new)
            or ((COMPOSABLE.search(path) or VUE_IMPORT.search(old) or VUE_IMPORT.search(new))
                and REACTIVITY.findall(old) != REACTIVITY.findall(new)))


def plan_document(path, text):
    """Require a plan title at the start of an ambiguously named document."""
    if PLAN.search(path) and not is_scratch(path):
        return True
    if not (PLAN_SUBJECT.search(path) or PLAN.search(path)):
        return False
    body = text.lstrip()
    if body.startswith("---\n"):
        body = body.partition("\n---\n")[2].lstrip()
    return bool(PLAN_TITLE.match(body))


def signs(tool, data):
    """(rule, evidence) pairs that one tool call shows."""
    if not isinstance(data, dict):
        return []
    if tool in WRITES:
        path = data.get("notebook_path" if tool == "NotebookEdit" else "file_path")
        if not isinstance(path, str) or not path or len(path) > 4_096 or is_scratch(path):
            return []
        name, text = SEPARATOR.split(path)[-1], _written(tool, data)
        found = []
        old = _written(tool, data, old=True)
        if TEST.search(path) or TEST_CLASS.search(path):
            if (test_file(path) and (SOURCE.search(path) or SCRIPT.search(path))
                    and (UI_TEST.search(text) or UI_TEST.search(old))):
                found.append(("branch-test-boundary", name))
        else:
            if _vue_change(path, old, text, tool):
                found.append(("branch-vue-structure", name))
            if INTERFACE.search(path):
                found.append(("branch-ui-acceptance", name))
        if QUALITY.search(path) or (MANIFEST.search(path) and (TOOL_SECTION.search(text) or TOOL_SECTION.search(old))):
            found.append(("branch-quality-checks", name))
        # Editing an existing plan, such as ticking a step, does not decompose work.
        if tool == "Write" and plan_document(path, text):
            found.append(("branch-implementation-units", name))
        if DOCUMENT.search(path) and not NOTES.search(path) and len(PROSE.findall(text)) >= MIN_PROSE:
            found.append(("branch-languages", name))
        return found
    if tool in SHELLS and isinstance(data.get("command"), str) and MOVE.search(data["command"][:MAX_TEXT]):
        return [("branch-quality-checks", "git mv")]
    if tool in AGENTS:
        description, agent = (value if isinstance(value, str) else ""
                              for value in (data.get("description"), data.get("subagent_type")))
        description = " ".join(description.split())[:200]
        if REVIEWER.search(agent[:200]) or (REVIEW.search(description) and not REPAIR.search(description)):
            return [("branch-bounded-review", description[:80] or agent[:80])]
    return []


def checked(event, rules, names, directory, *, clock=time.time):
    """Conditional advice about the proposed edit, independent of successful writes at Stop."""
    tool = event.get("tool_name")
    if (event.get("hook_event_name") != "PreToolUse" or not directory or not isinstance(tool, str)
            or tool not in WRITES or page_reader(event)):
        return {}
    found = dict(signs(tool, event.get("tool_input")))
    for row in BRANCHES:
        if not row.advice or row.rule not in found or row.rule not in rules or row.skill not in names:
            continue
        scan = ledger(_path(event), [row], event=event, material_only=True)
        if scan and (row.skill, row.references[0]) in scan[2]:
            continue
        if _first(event, directory, "branch-note", clock, event.get("cwd"), row.rule):
            message = (f"Assay branch note: {row.advice} If needed, see "
                       f"{row.skill}/references/{row.references[0]}.")
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": message}}
    return {}


def opened_by_relay(path, *, event):
    """Whether the session's turn at a transcript's tail began with relayed messages only; False when unsure.

    A peer's message is a meta entry, which does not start a turn for the other
    checks, so it counts here by its origin. The turn's opening is the run of user
    entries before its first assistant entry; one prompt the owner typed among them
    makes the turn the owner's.
    """
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return False
    opened = False
    try:
        for entry, content in _scoped_entries(path, Reads((), event=event)):
            kind = entry.get("type")
            if kind == "assistant":
                if opened:
                    return True
                continue
            if kind != "user":
                continue
            if _relayed_entry(entry, content):
                opened = True
            elif _prompt(entry, content):
                return False
            elif opened and _tool_result(content):
                return False  # Delivered inside a running turn, which began earlier.
    except (OSError, ValueError):
        return False
    return opened


def ledger(path, rows, *, event, needed=False, material_only=False):
    """(evidence, loaded, read) from a transcript's tail, or None when it cannot be read.

    Evidence maps each row's rule to what this turn showed for it: lines of
    its messages saying something is absent, or the files and launches its
    tool calls name. Loaded holds the rows' skills loaded since the latest
    compaction, read the (skill, reference) pairs supplied in that span.
    Without evidence in the turn, and unless
    needed says the final message holds some, the scan stops at the turn's start.
    """
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    skills = {row.skill for row in rows}
    wanted = {(row.skill, reference) for row in rows for reference in row.references}
    rules = {row.rule for row in rows}
    reads = Reads(wanted | {(name, None) for name in skills}, event=event)
    evidence, in_turn = {}, not material_only

    def note(rule, items):
        if rule in rules and items:
            evidence.setdefault(rule, []).extend(items)

    try:
        for entry, content in _scoped_entries(path, reads):
            kind = entry.get("type")
            completed = reads.observe(entry)
            if not in_turn:
                continue
            if kind == "user" and _prompt(entry, content):
                in_turn = False
                if not evidence and not needed:
                    break  # Nothing to check: earlier loads and reads would go unused.
            if kind != "assistant" or not isinstance(content, list):
                continue
            delivered = False
            for block in content:
                if not isinstance(block, dict):
                    continue
                data = block.get("input")
                if block.get("type") == "text":
                    note(COVERAGE, _absent(block.get("text")))
                if block.get("type") != "tool_use" or not isinstance(data, dict):
                    continue
                tool = block.get("name")
                if tool == HANDBACK:
                    if not reads.current_turn and delivered_report(block, completed):
                        delivered = True
                    else:
                        note(COVERAGE, _absent(data.get("message")))
                if block.get("id") in completed:
                    for rule, item in signs(tool, data):
                        note(rule, [item])
            # A coordinator message can interrupt a task. Keep earlier signs until
            # its delivery is confirmed, and keep looking for skill loads beyond it.
            if delivered:
                in_turn = False
                if not evidence and not needed:
                    break
    except (OSError, ValueError):
        return None
    return evidence, reads.available, wanted & (reads.confirmed | reads.supplied)


def _quote(line):
    line = " ".join(line.split())
    return "“" + (line if len(line) <= MAX_QUOTE else line[:MAX_QUOTE - 1] + "…") + "”"


def stopped(event, rules=RULES, skills=None):
    """Continuation feedback on Stop or SubagentStop naming each reference this turn's signs call for, else {}.

    Rules are the enabled rows; skills, when given, are the enabled skill names.
    """
    name = event.get("hook_event_name")
    if name not in {"Stop", "SubagentStop"} or event.get("stop_hook_active"):
        return {}
    if name == "SubagentStop" and not event.get("agent_id"):
        return {}
    rows = [row for row in BRANCHES if row.rule in rules and (skills is None or row.skill in skills)]
    if not rows:
        return {}
    path = event.get("agent_transcript_path") if name == "SubagentStop" else event.get("transcript_path")
    # A subagent's notifications arrive inside its packet, whose final stop stays checked.
    if name == "Stop" and opened_by_relay(path, event=event):
        return {}
    last = event.get("last_assistant_message")
    final = _absent(last[:MAX_TEXT]) if isinstance(last, str) and any(row.rule == COVERAGE for row in rows) else []
    scan = ledger(path, rows, event=event, needed=bool(final))
    if not scan:
        return {}
    evidence, loaded, read = scan
    if final:
        evidence[COVERAGE] = [*final, *evidence.get(COVERAGE, [])]
    lines = []
    for row in rows:
        items = list(dict.fromkeys(evidence.get(row.rule, [])))
        unread = [reference for reference in row.references if (row.skill, reference) not in read]
        if not items or row.skill not in loaded or not unread:
            continue
        shown = "; ".join(_quote(item) if row.rule == COVERAGE else item for item in items[:MAX_ITEMS])
        line = (f"- {row.skill}: {' and '.join('references/' + reference for reference in unread)}, which the "
                f"skill names for {row.condition}; this turn {row.sign} ({shown}).")
        if row.rule == COVERAGE:
            line += (" Evidence absent from the examined scope is not proof that it does not exist; a claim "
                     "already limited to what was examined and naming that scope needs no correction.")
        lines.append(line)
    if not lines:
        return {}
    who = "this subagent" if name == "SubagentStop" else "this session"
    closing = ("The answer already given stands. After checking, one short line is enough when nothing changes, "
               "otherwise only the corrections that would change the user's code, conclusions or decisions, without "
               "repeating the answer." if name == "SubagentStop" else
               UNCHANGED + "Only corrections that would change the user's code, conclusions or decisions need more, "
               "without repeating the answer.")
    # Stated as facts, as the skill gate's feedback is.
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": "\n".join([
        f"Assay branch check: {who} received the skills below. Delivery of the cited references is unconfirmed. "
        "Use any applicable section already available and open only what is missing.", *lines, closing])}}
