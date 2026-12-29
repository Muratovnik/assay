"""English model-facing skill guidance for every request, in any input language.

The model judges which skills apply; no rule matches the user's words. Only an
explicit skill choice ("use code-change", `$code-change`) is recognized
deterministically. No model calls, tool calls or permissions.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import tomllib

MAX_PROMPT = 16_384
MAX_CONTEXT = 900
MAX_CHECK = 2_700
MAX_CUE = 80
DELEGATION_SKILL = "skill/route-subagents"
SKILL_CHECK = "skill-check"
SKILL_GATE = "skill-gate"
# Claude source checks: the notes after a fetch and a search and the stop check of full-read claims.
FETCH_NOTE = "fetch-note"
SEARCH_NOTE = "search-note"
# The note on a WebFetch result that covers only part of a long page.
TRUNCATION_NOTE = "truncation-note"
READ_CLAIMS = "read-claims"
# The Claude note on an edit that changes an existing test; repeated from changed_tests.RULE, kept equal by a test.
TEST_CHANGE_NOTE = "test-change-note"
# Refuse a turn's first question to the owner, naming the sources its claims need.
QUESTION_SOURCES = "question-sources"
UI_REVIEW = "ui-rendered-review"
# The Claude stop check of skill references a turn's own actions call for, one rule per row.
# This file is also loaded standalone, so it repeats branches.RULES; a test keeps the two equal.
BRANCH_RULES = ("coverage-claims", "branch-vue-structure", "branch-quality-checks", "branch-bounded-review",
                "branch-implementation-units", "branch-ui-acceptance", "branch-test-boundary", "branch-languages")
# A note on a tool call that suggests a skill, one rule per row.
# Repeated from midturn.RULES for the same reason; a test keeps the two equal.
MIDTURN_RULES = ("midturn-evidence-research", "midturn-code-change", "midturn-test-writing", "midturn-ui-delivery",
                 "midturn-technical-writing", "midturn-skill-evaluation", "midturn-critical-discussion")
# Shell repetition, repeated from reruns.RULES and kept equal by a test.
RERUN_RULES = ("rerun-diagnostic-reproducer",)
# Report reminders and checks, repeated from reports.RULES and kept equal by a test.
REPORT_RULES = ("report-verification", "plan-existing")
# The Claude refusal of a subagent's first hand-back that the stop checks have feedback for.
HANDBACK_HOLD = "handback-hold"
# The language and size of the report a subagent writes, stated at its start.
REPORT_FORM = "report-form"
# Client-specific guidance on work still running at handoff.
WAIT_FORM = "wait-form"
# Phrase rules retired in favor of the skill check, and the report check's former
# reuse row. Old settings that disable them stay valid and do nothing, instead of
# breaking the hooks.
RETIRED_RULES = frozenset({"test-audit", "test-writing", "research", "reuse-lookup", "reuse-question",
                           "planning", "audit", "ui-delivery", "code-change", "delegation", "report-reuse"})
OPAQUE_TEXT = " [data] "
SKILL_NAME = re.compile(r"(?:\$|/assay:|assay:)?([a-z][a-z0-9-]{0,63})(?![\w-])")
EXPLAIN = re.compile(r"^(?:what|how|why|explain|что|как|почему|объясни|расскажи|не\b|do not\b|don't\b)", re.I)
QUOTES = ('"', "'", "«", "“")


class RuleSet(list):
    """Explicitly selectable skills in check order, and whether the check runs."""

    def __init__(self, rules, skill_check, skill_gate=False, skills_root="", fetch_note=False, read_claims=False,
                 branch_rules=(), midturn_rules=(), rerun_rules=(),
                 report_rules=(), handback_hold=False, search_note=False, report_form=False, wait_form=False,
                 question_sources=False, truncation_note=False, ui_review=False, test_change_note=False):
        super().__init__(rules)
        self.skill_check = skill_check
        # The Claude stop gate holds a reply to the skills its check line names.
        self.skill_gate = skill_check and skill_gate
        # Where a subagent without the skill tool reads each SKILL.md.
        self.skills_root = skills_root
        # Independent of the skill check: it reads sources, not skills.
        self.fetch_note = fetch_note
        self.search_note = search_note
        self.truncation_note = truncation_note
        self.read_claims = read_claims
        self.question_sources = question_sources
        # Independent of the skill check: it names a report line, not a skill to load.
        self.test_change_note = test_change_note
        self.ui_review = ui_review and skill_check
        # Rows of the stop check that hold a turn to the references its own actions call for.
        self.branch_rules = frozenset(branch_rules)
        # Rows of the note on a tool call that shows a skill this session has not loaded. The note
        # points at the skill check, so it goes when the check does.
        self.midturn_rules = frozenset(midturn_rules) if skill_check else frozenset()
        # The rerun note names a reference, not a skill to load, so it stays without the skill check.
        self.rerun_rules = frozenset(rerun_rules)
        self.report_rules = frozenset(report_rules)
        # It applies the stop checks that remain enabled, so it needs no skill check of its own.
        self.handback_hold = handback_hold
        # Independent of the skill check: it shapes the report, not the choice of skills.
        self.report_form = report_form
        self.wait_form = wait_form


def load_rules(root: Path, *, disabled_rules=(), disabled_skills=()):
    catalog = tomllib.loads((root / "catalog.toml").read_text(encoding="utf-8"))
    document = tomllib.loads((root / "hooks/activation-rules.toml").read_text(encoding="utf-8"))
    if set(document) != {"schema", "skills"} or document["schema"] != 2 or not isinstance(document["skills"], list):
        raise ValueError("invalid skill map document")
    assets = {asset["id"]: asset for asset in catalog["assets"] if asset["kind"] == "skill"}
    known = {SKILL_CHECK, SKILL_GATE, FETCH_NOTE, SEARCH_NOTE, READ_CLAIMS, QUESTION_SOURCES, TRUNCATION_NOTE,
             HANDBACK_HOLD, REPORT_FORM, WAIT_FORM, UI_REVIEW, TEST_CHANGE_NOTE,
             *BRANCH_RULES,
             *MIDTURN_RULES, *RERUN_RULES, *REPORT_RULES}
    if set(disabled_rules) - RETIRED_RULES - known or set(disabled_skills) - set(assets):
        raise ValueError("unknown disabled rule/skill")
    rules, seen, content = [], [], []
    for item in document["skills"]:
        if not isinstance(item, dict) or set(item) != {"skill", "cue"} or item["skill"] not in assets:
            raise ValueError("skill map entry references unknown catalog skill")
        cue = item["cue"]
        if (not isinstance(cue, str) or not 0 < len(cue) <= MAX_CUE or not cue.isascii()
                or not cue.isprintable() or cue != cue.strip()):
            raise ValueError("skill map cue must be short printable ASCII")
        seen.append(item["skill"])
        path = (root / assets[item["skill"]]["path"] / "SKILL.md").resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("skill escapes installed plugin")
        if not path.is_file() or item["skill"] in disabled_skills:
            continue
        content.append((item["skill"], hashlib.sha256(path.read_bytes()).hexdigest()))
        rules.append({"id": "explicit:" + item["skill"], "skill": item["skill"], "cue": cue})
    if sorted(seen) != sorted(set(seen)) or set(seen) != set(assets):
        raise ValueError("skill map must name every catalog skill exactly once")
    skills_root = str(root.resolve() / "skills")
    result = RuleSet(rules, SKILL_CHECK not in disabled_rules, SKILL_GATE not in disabled_rules, skills_root,
                     FETCH_NOTE not in disabled_rules, READ_CLAIMS not in disabled_rules,
                     [rule for rule in BRANCH_RULES if rule not in disabled_rules],
                     [rule for rule in MIDTURN_RULES if rule not in disabled_rules],
                     [rule for rule in RERUN_RULES if rule not in disabled_rules],
                     [rule for rule in REPORT_RULES if rule not in disabled_rules],
                     HANDBACK_HOLD not in disabled_rules, SEARCH_NOTE not in disabled_rules,
                     REPORT_FORM not in disabled_rules, WAIT_FORM not in disabled_rules,
                     question_sources=QUESTION_SOURCES not in disabled_rules,
                     ui_review=UI_REVIEW not in disabled_rules,
                     truncation_note=TRUNCATION_NOTE not in disabled_rules,
                     test_change_note=TEST_CHANGE_NOTE not in disabled_rules)
    # The installation path is the owner's; bound the text the catalog controls.
    if longest_check(rules) > MAX_CHECK:
        raise ValueError("skill check exceeds its context bound")
    version = root / "VERSION"
    revision = version.read_text(encoding="utf-8").strip() if version.is_file() else None
    scope = [revision, rules, content, sorted(known.intersection(disabled_rules))]
    fingerprint = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()
    return result, fingerprint


def longest_check(rules):
    """Length of the longest skill check variant these rules produce."""
    full = RuleSet(rules, True)
    every = [rule["skill"].split("/", 1)[1] for rule in rules]
    # The loaded-skills hint comes only from the Claude gate's records.
    return max(len(skill_check(full, loaded=every)), len(skill_check(full, client="codex")),
               len(subagent_check(full, client="codex")))


def request_text(prompt, known_names):
    if not isinstance(prompt, str) or len(prompt) > MAX_PROMPT:
        return ""
    from markdown_it import MarkdownIt
    # CommonMark, not a second hand-written markdown parser. Blockquotes,
    # fenced/indented code, lists and headings are data rather than requests.
    tokens = MarkdownIt("commonmark").parse(prompt)
    for index, token in enumerate(tokens):
        if token.type != "inline" or token.level != 1 or not index or tokens[index - 1].type != "paragraph_open":
            continue
        parts = []
        for child in token.children or []:
            if child.type == "text":
                parts.append(child.content)
            elif child.type == "code_inline":
                name = SKILL_NAME.fullmatch(child.content)
                # Preserve a barrier: dropping data could manufacture a choice.
                parts.append(child.content if name and name[1] in known_names else OPAQUE_TEXT)
            elif child.type in {"html_inline", "image"}:
                parts.append(OPAQUE_TEXT)
            elif child.type in {"softbreak", "hardbreak"}:
                parts.append(" ")
        # Only the first actual request paragraph; a pasted second document
        # cannot select a skill after an explanatory first paragraph.
        return " ".join("".join(parts).split()).strip()
    return ""


def continuation_request(prompt):
    """Recognize only a whole, plain continuation request, never a task or consent.

    Additional paragraphs, quoted/code examples and scope modifiers must go
    through ordinary task selection; they must not inherit an old hint.
    """
    if not isinstance(prompt, str) or len(prompt) > MAX_PROMPT:
        return False
    try:
        from markdown_it import MarkdownIt
    except ImportError:
        # Without the parser nothing counts as a continuation; the stateful
        # path must not take the parser-free skill check down with it.
        return False
    tokens = MarkdownIt("commonmark").parse(prompt)
    if [token.type for token in tokens] != ["paragraph_open", "inline", "paragraph_close"]:
        return False
    children = tokens[1].children or []
    if not children or any(child.type != "text" for child in children):
        return False
    text = prompt.strip()
    return re.fullmatch(
        r"(?:(?:please|пожалуйста)[, ]+)?(?:continue|resume|go on|go ahead|продолжай|продолжи|продолжим)[.!]?",
        text, re.I) is not None


def explicit_selection(text, rules):
    explicit = re.match(
        r"^(?:use|apply|используй|примени)\s+(?:(?:the\s+)?skills?\s+|the\s+|навык[и]?\s+)?(.+)$",
        text, re.I)
    if not explicit and not text.startswith(("$", "/assay:")):
        return []
    selection = explicit[1] if explicit else text
    found = []
    # Stop at the first non-name: later quoted or negated methods are not choices.
    for segment in re.split(r"\s*(?:,|\band\b|\bи\b)\s*", selection, flags=re.I):
        match = SKILL_NAME.match(segment)
        rule = next((r for r in rules if match and r["skill"] == "skill/" + match[1]), None)
        if not rule:
            break
        if rule not in found:
            found.append(rule)
        if segment[match.end():].strip() or len(found) == 2:
            break
    return found


def select(prompt, rules):
    """The skills a request names explicitly; ordinary wording selects nothing."""
    names = {rule["skill"].split("/", 1)[1] for rule in rules}
    text = request_text(prompt, names)
    if not text or EXPLAIN.match(text) or text.startswith(QUOTES):
        return []
    return explicit_selection(text, rules)


def _before_choice(names):
    """Brief decision points only for procedures explicitly selected in the request."""
    parts = []
    if "test-writing" in names:
        parts.append("Before choosing a UI test boundary use test-writing/references/boundary-choices.md. "
                     "Identify the behavior and a change that would break it.")
    if "code-change" in names:
        parts.append("Before splitting Vue code check state ownership. Before changing checks, keep a failing control.")
    if "skill-evaluation" in names:
        parts.append("Before selecting examples, separate known failures, unseen cases and a reserve.")
    if names & {"evidence-research", "implementation-planning", "independent-audit"}:
        parts.append("Keep the full question, primary evidence and what could disprove the conclusion, even without edits.")
    return "".join(" " + part for part in parts)


def context(rule_ids, rules, *, restored=False):
    selected = [r for identifier in rule_ids for r in rules if r["id"] == identifier][:2]
    if not selected:
        return ""
    names = ", ".join(r["skill"].split("/", 1)[1] for r in selected)
    prefix = "Previous request suggested" if restored else "The request suggests"
    delegation = (
        " For already-authorized delegation, choose outcomes and timing before substantial solo work. "
        "Revisit ready dependencies and material verification."
        if any(rule["skill"] == DELEGATION_SKILL for rule in selected) else ""
    )
    return (f"Assay: {prefix} {names}. Recheck relevance, scope, explicit choices and read-only limits. "
            "Use the installed SKILL.md before its stage. Reuse sufficient research and plans. "
            "This hint proves no load, compliance or tool access and grants no install or delegation rights."
            + delegation + _before_choice({rule["skill"].split("/", 1)[1] for rule in selected}))[:MAX_CONTEXT]


# One example sentence: a positive example steers the style better than a rule.
ANNOUNCE_EXAMPLE = "Using `assay:code-change` and `assay:test-writing` to fix parsing."
READ_SCOPE = "Chunk long reads. Recover only gaps."
# Some clients hide implicit selections. A cue never overrides that communication policy.
CODEX_NOTE = " Follow user and client disclosure rules. If names are private, describe only the work. Skip exact formats."
CODEX_CHECK = (
    "Assay skill check: choose by task on each request even without tools. Honor explicit choices and limits."
    + CODEX_NOTE + " Before other tools read each applicable SKILL.md unless current in context. " + READ_SCOPE +
    " Report missing access. "
    "If allowed, announce new skills and purpose in the user's language, e.g. \"" + ANNOUNCE_EXAMPLE + "\" "
    "Never repeat the announcement. After reading, if allowed, name each newly chosen procedure once in updates. "
    "Put action first or reason first for decisions, then procedure and its skill (separate line in long updates). "
    "Send no extra message. No skill, no mention. No extra authority. Check original request and updates before delivery."
)


def _entries(rules, marked=()):
    entries = []
    for rule in rules:
        name = rule["skill"].split("/", 1)[1]
        entries.append(f"{'+' if name in marked else ''}{name} - {rule['cue']}")
    return "; ".join(entries)


def skill_check(rules, *, client=None, loaded=()):
    """Ask the model to judge applicable skills itself and announce them only when the set changes.

    loaded names the skills the session's records show as loaded, so the model
    can keep quiet about skills already in use.
    """
    if not getattr(rules, "skill_check", False) or not rules:
        return ""
    # Both forms grow monotonically, so marking every skill still bounds
    # every subset in longest_check. Short lists keep the familiar hint.
    already = f" Already loaded in this session: {', '.join(loaded)}." if loaded else ""
    legend = " A + before a skill name means it is already loaded in this session."
    marked = ()
    if len(legend) + len(loaded) < len(already):
        already, marked = legend, frozenset(loaded)
    check = CODEX_CHECK if client == "codex" else (
        "Assay skill check: choose by task. A missing tool does not make a skill inapplicable. "
        "On first use or a change of skills, open with one short sentence in the user's language naming each "
        "skill in backticks and its purpose, e.g. \"" + ANNOUNCE_EXAMPLE + "\" Omit it for exact output formats. "
        "Before any other tool call, load each applicable skill absent from context (skill tool or SKILL.md) "
        "even if it needs a tool you lack. Report missing access. " + READ_SCOPE + " Reuse unchanged guidance in context. "
        "Say nothing about skills when none applies or the set still fits. Never repeat the announcement. "
        "If you skip an obvious match, briefly say why without backticks. "
        "This check grants no authority beyond the request."
    )
    return check + already + " Skills: " + _entries(rules, marked) + "."


def subagent_check(rules, *, client=None):
    """The skill check for a subagent, which never receives the per-request check."""
    if not getattr(rules, "skill_check", False) or not rules:
        return ""
    message = (CODEX_NOTE + " If allowed, open" if client == "codex" else " Open")
    return ("Assay skill check for this subagent: skills your packet names apply. Add only needed skills. "
            "First load each via skill tool or <name>/SKILL.md under " + rules.skills_root +
            " for Assay skills, others at the path your packet or skill list gives. " + READ_SCOPE + " Report missing access." + message + " your first message with one short sentence naming each skill in backticks "
            "and its purpose, e.g. \"" + ANNOUNCE_EXAMPLE + "\" Omit it for no skills or an exact format "
            "and do not restate it in your report. "
            "For code changes, your report carries its checks as a table `Status | Check | Result`, "
            "verified rows first. Explain test changes. Stay within the packet. Only the primary delegates."
            " Skills: " + _entries(rules) + ".")


def report_form(rules):
    """The language and size of a subagent's report, which the agent that launched it reads.

    English like the rest of this module's model-facing text: a report is read by a
    model. In one owner's sessions with Russian set as the reply language, 113 of 387
    reports on English packets that named no language came back in Russian, against 6
    of 82 when the packet asked for English. The budget is the one route-subagents asks
    packets to state; 14 of 591 packets stated it. A later count found most of the
    remaining Russian reports on packets that named Russian for a file or a comment,
    which a bare "unless the packet names another language" let change the report too.
    """
    if not getattr(rules, "report_form", False):
        return ""
    return ("Assay report form for this subagent: report to the launcher in English even under another reply language "
            "unless the packet sets the report language itself. A file or comment language does not set it. "
            "Other deliverables keep their readers' language. Stay within about 1,500 tokens unless the packet sets "
            "another budget. Mark early messages provisional. Name the superseded version in corrections. "
            "Match the original packet and updates to results. Lead with the version and caveats, "
            "keep every finding, evidence pointer, check and unresolved issue. Link extra detail only in an assigned "
            "file. When the packet fixes an exact output format, follow it instead.")


# The one statement of how a Claude Code worker waits: the quoted line of this section.
WAIT_SOURCE = "route-subagents/references/claude-code-routing.md"
WAIT_HEADING = "## Waiting inside a background worker"


def packet_line(skills_root):
    """The quoted wait line of the route-subagents reference as one line, or "" when it is not there."""
    try:
        text = (Path(skills_root) / WAIT_SOURCE).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""
    section = text.partition(f"\n{WAIT_HEADING}\n")[2].partition("\n## ")[0]
    quoted = re.search(r"(?m)(?:^> .*\n)+", section)
    return " ".join(line[2:].strip() for line in quoted[0].splitlines()) if quoted else ""


def wait_form(rules, *, client=None):
    """How a subagent waits for a long run, whatever its packet foresaw.

    The packet line reaches only the workers whose launcher expected a long wait; a
    reviewer that met one unforeseen ended its turn on its run, which wakes the launcher
    at every stop and lets the worker's cache expire. The line was measured on Claude
    Code's Bash tool only, so the Codex note specifies the outcome without its syntax.
    """
    if not getattr(rules, "wait_form", False):
        return ""
    if client == "codex":
        return ("Assay wait form for this subagent: follow a finite job to completion, failure or explicit handoff. "
                "For a persistent service check readiness. A launch alone proves neither.")
    line = packet_line(rules.skills_root)
    return f"Assay wait form for this subagent: {line} A packet that says how to wait wins." if line else ""


FIRST_USE_CHECK = " Before first use, match version and caveats to the request. Recheck affected uses on correction."
RELAY_CHECK = ("Assay skill check: relayed report or notification, not a new request. "
               "If the task changes, revisit the last full skill check." + FIRST_USE_CHECK)
# A message can carry a task, so the line says so; the list itself stays in the last full check.
MESSAGE_CHECK = ("Assay skill check: message from another session or agent, not the owner's request. "
                 "For a new or changed task, revisit the last full skill check." + FIRST_USE_CHECK)
# How a transcript opens a message another session or agent sends this one; the hook's prompt lacks this line.
PEER = "Another Claude session sent a message"
PEER_TAGS = ("<cross-session-message", "<agent-message")


def relay(prompt):
    """What the client relays in this prompt instead of the owner typing it: "report", "message" or None.

    Claude Code delivers a background task's notification and a subagent's
    hand-back as prompts ("report"). In 30 live sessions four of five skill
    checks went to them, and in the largest none was followed by a skill load.
    A message another session or agent sends ("message") opens with a message tag.
    A transcript puts a fixed line before the tag and the hook's prompt does not:
    while this asked for the line, 53 of 53 such messages in a month got the full
    check. The message can carry a task, which its own short line names.
    """
    if not isinstance(prompt, str):
        return None
    head = prompt.lstrip()[:600]
    if head.startswith("<task-notification>") or ("<agent-message" in head and "[Subagent hand-back]" in head):
        return "report"
    if head.startswith(PEER_TAGS) or (head.startswith(PEER) and any(tag in head for tag in PEER_TAGS)):
        return "message"
    return None


def relayed(prompt):
    """Whether the client relays this prompt instead of the owner typing it."""
    return relay(prompt) is not None


def evaluate(event, rules, *, client=None, loaded=()):
    """Pure decision: no filesystem state beyond the installed wait line, subprocesses, permissions or rewrites.

    The caller supplies the client and the skills already loaded; this reads neither.
    """
    if event.get("hook_event_name") == "SubagentStart":
        parts = (subagent_check(rules, client=client), report_form(rules), wait_form(rules, client=client))
        return {"rule_ids": [], "context": "\n".join(part for part in parts if part)}
    if event.get("hook_event_name") != "UserPromptSubmit":
        return {"rule_ids": [], "context": ""}
    kind = relay(event.get("prompt"))
    if kind:
        # One line keeps a mid-task change of skills possible without repeating the list.
        line = RELAY_CHECK if kind == "report" else MESSAGE_CHECK
        return {"rule_ids": [], "context": line if getattr(rules, "skill_check", False) and rules else ""}
    try:
        ids = [rule["id"] for rule in select(event.get("prompt"), rules)]
    except ImportError:
        # Without the Markdown parser no explicit choice is recognized; the
        # check itself does not read the prompt and still applies.
        ids = []
    parts = (context(ids, rules), skill_check(rules, client=client, loaded=loaded))
    return {"rule_ids": ids, "context": "\n".join(part for part in parts if part)}
