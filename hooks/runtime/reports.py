"""Hold a Claude turn that changed code or wrote a plan to the report lines its skills ask for.

A hook cannot judge whether a check was the right one or whether something
already existed, but it can see that the line stating it is missing. Each row
pairs a sign in the turn's own tool calls with a line the final message or the
written plan must carry: a table row or a line labelled `Verified` or `Not
verified` after editing code, a `What already exists` section in a plan file.
An ambiguous filename needs a plan title even if implementation-planning
was delivered. Researchers may read the entire skill to classify it.
The Russian and Chinese labels the skills
name count too; see LABELS.
There is no row for the reuse line: whether a reuse decision was taken is not
visible in the tool calls, and a `Reuse: not applicable` line written to satisfy
the check reports no decision. On Stop or SubagentStop the turn
continues once with one note naming each missing line. It is never a block, runs
no model and stores nothing. A write made through a shell command is seen only
when the turn stages the file with `git add`. While a background launch of the
main session's turn still runs, the verification line is not asked for yet.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from .branches import WRITES, plan_document
from .patches import MAX_FILE, edited as _edited
from .midturn import SEPARATOR, SHELLS, classify
from .receipts import Reads, outcome, packet
from .skill_gate import _prompt, _scoped_entries, delivered_report, transcript


@dataclass(frozen=True)
class Row:
    rule: str  # The ID that disabled_rules turns off.
    skill: str  # The skill whose report contract the line belongs to.
    missing: str  # What the note says is absent, completed by the files.
    line: str  # The form of the line the skill asks for.


ROWS = (
    Row("report-verification", "code-change", "the verification report is missing or unfinished",
        "a table `Status | Check | Result` with a `Verified` row per material check, labels in the reply's language "
        "if it is Russian or Chinese, otherwise in English"),
    Row("plan-existing", "implementation-planning", "the section on what already exists is missing or empty",
        "a `What already exists` section: capabilities and solutions considered, where they were looked for, why "
        "each fits or not"),
)
RULES = tuple(row.rule for row in ROWS)

MAX_TEXT = 65_536
MAX_ITEMS = 3
# The labels the skills name, in English with their forms in LANGUAGES. A report or plan in any other
# language keeps the English ones. code-change names the table's labels and implementation-planning the
# heading; a test holds both passages to this table. The check reads the two statuses and the heading.
LANGUAGES = ("Russian", "Chinese")
LABELS = {
    "Status": ("Статус", "状态"),
    "Check": ("Проверка", "检查"),
    "Result": ("Итог", "结果"),
    "Verified": ("Проверено", "已验证"),
    "Not verified": ("Не проверено", "未验证"),
    "What already exists": ("Что уже есть", "已有什么"),
}


def _forms(*labels):
    """An alternation of every form of the labels, a space matching any run of spaces or tabs."""
    return "|".join(re.escape(form).replace("\\ ", "[ \\t]+") for label in labels for form in (label, *LABELS[label]))


STATUS = r"(?:\*\*|__)?(?:" + _forms("Not verified", "Verified") + r")(?:\*\*|__)?[ \t]*"
LABEL = re.compile(r"(?:(?:[-*+]|\d+[.)])[ \t]+)?" + STATUS + r"[:：]", re.I)
CELL = re.compile(r"(?:\|[ \t]*)?" + STATUS + r"\|", re.I)
DIVIDER = re.compile(r"(?<!\\)\|")
ALIGNMENT = re.compile(r":?-+:?")
HEADING = re.compile(r"(#{1,6})(?:[ \t]|$)")
FENCE = re.compile(r"`{3,}|~{3,}")
# A heading may go on after the label; Chinese, written without spaces, needs no word boundary there.
EXISTING = re.compile(r"#{1,6}[ \t]+(?:\d+[.)][ \t]*)?(?:" + _forms("What already exists")
                      + r")(?:(?<![\u4e00-\u9fff])\b|(?<=[\u4e00-\u9fff]))", re.I)
# A file that holds behavior: source, a test or an interface.
CODE = frozenset({"midturn-code-change", "midturn-test-writing", "midturn-ui-delivery"})
# What the client answers when a launched command or agent keeps running after the call returns, or when
# it moved a running command to the background; a moved command's line may follow the output it printed.
BACKGROUND = re.compile(r"Command running in background with ID: |Async agent launched successfully"
                        r"|Command was moved to the background \(ID: "
                        r"|Command did not complete within its \d+s timeout and was moved to the background \(ID: ")
LAUNCH_ID = re.compile(r"(?:with ID: |agentId: |\(ID: )([\w-]+)")
# The calls that stop a background task, and the input naming it.
STOPS = {"TaskStop": "task_id", "KillShell": "shell_id"}
NOTIFICATION = "<task-notification"
# The names a notification gives its task.
NOTIFIED = re.compile(r"<(?:task-id|tool-use-id)>([^<\s]+)</")
MAX_NOTIFICATION = 4_096
# The paths of `git add`, up to the end of that command.
GIT_ADD = re.compile(r"\bgit(?:\s+-C\s+\S+)?\s+add\s+([^;&|\n]+)")


def _report_lines(text):
    """Top-level lines, with None for opaque content that can end a table or fill a plan section."""
    fence = ""
    for raw in text[:MAX_TEXT].splitlines():
        line = raw.lstrip(" ")
        if len(raw) - len(line) > 3 or line.startswith("\t"):
            if not fence and line.strip():
                yield None
            continue
        marker = FENCE.match(line)
        if fence:
            if marker and marker[0].startswith(fence) and not line[marker.end():].strip():
                fence = ""
        elif marker and (line.startswith("~") or "`" not in line[marker.end():]):
            fence = marker[0]
            yield None
        else:
            yield line


def _filled(value):
    return bool(value.strip().strip("*_").strip())


def _verification(text):
    """Return (reported, unfinished). A filled row cannot settle a different check in the same report."""
    reported = header = empty_table = False
    labels = ("Status", "Check", "Result")
    for line in _report_lines(text):
        if line is None:
            header = empty_table = False
            continue
        cell = CELL.match(line)
        if cell:
            fields = DIVIDER.split(line[cell.end():], maxsplit=2)
            filled = len(fields) >= 2 and all(_filled(value) for value in fields[:2])
            if header and not filled:
                return False, True
            reported |= filled
            empty_table = False
            continue
        label = LABEL.match(line)
        if label and _filled(line[label.end():]):
            reported = True
        if "|" not in line:
            header = False
            if line.strip():
                empty_table = False
            continue
        fields = [s.strip().strip("*_") for s in DIVIDER.split(line.strip().strip("|"), maxsplit=3)]
        empty_table = header and len(fields) == 3 and all(ALIGNMENT.fullmatch(s) for s in fields)
        # A custom status still belongs to this table. Only an actual
        # boundary above ends it, even if a known status follows later.
        header = header or (len(fields) == 3 and all(
            field in (key, *LABELS[key]) for key, field in zip(labels, fields)))
    return reported and not empty_table, empty_table


def outstanding(notices, *, review, decisions=(), read=None):
    """Keep the original inventory unless the receiver revalidates a disposition."""
    from .decisions import Decision, Revision, Status

    pending = []
    for notice in notices:
        source = f"{review.source}:{notice['id']}:{notice['kind']}"
        required = Revision(source, review.version)
        matches = [d for d in decisions if isinstance(d, Decision) and d.condition == required]
        if len(matches) != 1 or read is None or matches[0].current(read).status is not Status.CONFIRMED:
            pending.append(notice)
    return pending


def has_verification(text):
    return _verification(text)[0]


def has_existing(text):
    level = 0
    for line in _report_lines(text):
        if line is None:
            if level:
                return True
            continue
        heading = HEADING.match(line)
        if heading:
            if not level or len(heading[1]) <= level:
                level = len(heading[1]) if EXISTING.match(line) else 0
        elif level and line.strip():
            return True
    return False


def missing_existing(path, text):
    return len(text) <= MAX_TEXT and plan_document(path, text) and not has_existing(text)


def incomplete_verification(text):
    """Only a visibly begun checks table with a missing value, never arbitrary prose or exact short output."""
    return len(text) <= MAX_TEXT and _verification(text)[1]


def _staged(command):
    """Code files a shell command stages with `git add`: the trace a shell edit leaves."""
    names = []
    for match in GIT_ADD.finditer(command[:MAX_TEXT]):
        for token in match[1].split():
            token = token.strip("'\"")
            if token and not token.startswith("-") and classify(token) in CODE:
                names.append(SEPARATOR.split(token)[-1])
    return names


def _oldest_first(names):
    """Names collected newest first, deduplicated, in the order the turn wrote them."""
    return list(dict.fromkeys(reversed(names)))


def _relayed(content):
    """Whether a prompt entry is a background task's notification and not the owner's message."""
    return isinstance(content, str) and content.lstrip().startswith(NOTIFICATION)


def _entries(path, subagent, reads):
    """A transcript's entries newest first, back to the turn's prompt or the latest compaction."""
    entries = []
    for entry, content in _scoped_entries(path, reads):
        if (entry.get("type") == "user" and _prompt(entry, content)
                and (subagent or not reads.in_directory(entry) or not _relayed(content))):
            break
        entries.append(entry)
    return entries


def _launched(result):
    """The lines of a tool result that say its command or agent runs on in the background."""
    if not isinstance(result, str):
        return []
    lines = result[-MAX_NOTIFICATION:].rstrip("\n").splitlines()[-2:]
    return [line for line in [result[:MAX_NOTIFICATION], *lines] if BACKGROUND.match(line)]


def _background(entries):
    """(index of the oldest background launch or -1, whether one still runs) over a turn's entries, newest first.

    A launch ends with a task notification that names it or a TaskStop or
    KillShell call that did. A block whose id is not a string names nothing.
    """
    ended, running, oldest = set(), False, -1
    for index, entry in enumerate(entries):
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        attachment = entry.get("attachment")
        queued = attachment.get("prompt") if isinstance(attachment, dict) and attachment.get("type") == "queued_command" else None
        origin = entry.get("origin")
        notified = isinstance(origin, dict) and origin.get("kind") == "task-notification"
        if entry.get("type") == "user" and isinstance(content, str) and (_relayed(content) or notified):
            ended.update(NOTIFIED.findall(content[:MAX_NOTIFICATION]))
        if _relayed(queued):
            ended.update(NOTIFIED.findall(queued[:MAX_NOTIFICATION]))
        if entry.get("type") != "assistant":
            continue
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            tool, data, ident = block.get("name"), block.get("input"), block.get("id")
            if not isinstance(tool, str) or not isinstance(data, dict) or not isinstance(ident, str) or not ident:
                continue
            result = outcome(block)
            if result and result.error is not False:
                continue
            if tool in STOPS:
                target = data.get(STOPS[tool])
                if result and isinstance(target, str):
                    ended.add(target)
            elif tool in SHELLS or tool in ("Agent", "Task"):
                lines = _launched(result.text) if result else []
                if lines or data.get("run_in_background") is True:
                    names = {ident}
                    names.update(name for line in lines for name in LAUNCH_ID.findall(line))
                    running |= names.isdisjoint(ended)
                    oldest = index
    return oldest, running


def packet_entries(path, reads):
    """Only the current subagent packet, including when a coordinator resumed the worker."""
    for entry, content in _scoped_entries(path, reads):
        if entry.get("type") == "user" and (packet(entry, content) or _prompt(entry, content)):
            break
        yield entry, content


def waiting(event):
    """Whether a subagent stops to wait for background work of its own, so this stop is not its final answer.

    The work is a background launch of the subagent's current packet, since its
    start or the coordinator's latest message, that has not ended. False when the
    transcript cannot be read or names no such launch, so the stop checks then
    run as on a final stop.
    """
    path = event.get("agent_transcript_path")
    if (event.get("hook_event_name") != "SubagentStop" or not event.get("agent_id")
            or not isinstance(path, str) or not path or len(path) > 4_096):
        return False
    try:
        entries = (entry for entry, _ in packet_entries(path, Reads((), event=event)))
        return _background(entries)[1]
    except (OSError, ValueError):
        return False


def _missing_section(target, text, edits):
    """Replay successful edits from the last write. An unknown final document proves no omission."""
    if not isinstance(text, str) or len(text) > MAX_FILE:
        return False
    for action, change in reversed(edits):
        text = _edited(action, change, text)
        if text is None:
            return False
    return missing_existing(target, text)


def turn(path, *, subagent=False, event=None):
    """(edited code files, plans without the section, whether a background launch still runs) of the turn at a tail.

    None when the transcript cannot be read. Files are named by their last path part.
    An edit that an earlier message of the turn already reported with its line is
    not named again. A subagent's report or a queued notification does not start
    a turn, so without this one report would be asked for again after every relayed
    message that follows it. A notification delivered as a prompt starts one, unless
    a background launch of this turn comes before it: a stop made to wait for that
    launch asked for nothing, so the edits before the notification are still due.
    A coordinator can also interrupt unfinished work. Across that boundary a
    successfully delivered hand-back counts like a message with the same line.
    """
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    edited, plans, written = [], {}, set()
    plan_edits = {}
    results = Reads((), event=event)
    verified = False  # A later message of the turn already carries the line.
    previous_packet = False
    try:
        entries = _entries(path, subagent, results)
        oldest, running = _background(entries)
        for index, entry in enumerate(entries):
            completed = results.observe(entry)
            message = entry.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if entry.get("type") == "user":
                if _prompt(entry, content) and index >= oldest:
                    break
                if subagent and packet(entry, content):
                    previous_packet = True
                continue
            if entry.get("type") != "assistant" or not isinstance(content, list):
                continue
            # Newest first within the message too, so a later edit is seen before the write it follows.
            for block in reversed(content):
                if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
                    verified = verified or has_verification(block["text"])
                    continue
                if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("id") not in completed:
                    continue
                tool, data = block.get("name"), block.get("input")
                if not isinstance(data, dict):
                    continue
                if tool in SHELLS and isinstance(data.get("command"), str) and not verified:
                    edited.extend(reversed(_staged(data["command"])))
                if tool not in WRITES:
                    continue
                target = data.get("notebook_path" if tool == "NotebookEdit" else "file_path")
                if not isinstance(target, str) or not target or len(target) > 4_096:
                    continue
                name, kind = SEPARATOR.split(target)[-1], classify(target)
                if kind in CODE and not verified:
                    edited.append(name)
                if target not in written and target.lower().endswith(".md"):
                    if tool == "Write":
                        written.add(target)  # A rewrite supersedes every earlier version.
                        if _missing_section(target, data.get("content"), plan_edits.pop(target, [])):
                            plans[target] = name
                    elif tool in ("Edit", "MultiEdit"):
                        plan_edits.setdefault(target, []).append((tool, data))
            # A report cannot cover another call in its own batch.
            if previous_packet and completed and not verified:
                verified = any(has_verification(report) for block in content
                               if (report := delivered_report(block, completed)))
    except (OSError, ValueError):
        return None
    return _oldest_first(edited), _oldest_first(list(plans.values())), running


def stopped(event, rules=RULES, skills=None):
    """Continuation feedback on Stop or SubagentStop naming each report line this turn's changes call for, else {}."""
    name = event.get("hook_event_name")
    if name not in {"Stop", "SubagentStop"} or event.get("stop_hook_active"):
        return {}
    if name == "SubagentStop" and not event.get("agent_id"):
        return {}
    rows = [row for row in ROWS if row.rule in rules and (skills is None or row.skill in skills)]
    last = event.get("last_assistant_message")
    if not rows or not isinstance(last, str):
        return {}
    path = event.get("agent_transcript_path") if name == "SubagentStop" else event.get("transcript_path")
    scan = turn(path, subagent=name == "SubagentStop", event=event)
    if not scan:
        return {}
    edited, plans, running = scan
    if plans:
        # A delivered skill alone does not establish the purpose of the document.
        planner = next(row.skill for row in ROWS if row.rule == "plan-existing")
        loads = transcript(path, {planner}, event=event)
        plans = plans if loads and planner in loads[1].available else []
    # A stop to wait for a background task is not the final message. A subagent's such stop gets no checks
    # at all (waiting); one that reaches this point is final, such as the hand-back the hold checks.
    waiting = running and name == "Stop"
    if waiting or (edited and has_verification(last)):
        edited = []
    shown = {"report-verification": ("edited", edited), "plan-existing": ("wrote", plans)}
    lines = []
    for row in rows:
        verb, files = shown[row.rule]
        if files:
            lines.append(f"- {row.skill}: this turn {verb} {', '.join(files[:MAX_ITEMS])} and {row.missing}; the "
                         f"skill asks for {row.line}.")
    if not lines:
        return {}
    who = "this subagent" if name == "SubagentStop" else "this session"
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": "\n".join([
        f"Assay report check: something the skill below asks for after {who}'s changes is missing:", *lines,
        "Add only what is missing, without repeating the answer; for a plan, add the section to the plan file. "
        "Preserve requested formats. Match each original requirement to the version checked and its actual result. "
        "Keep failed attempts, unresolved caveats and explicit handoffs clear to the recipient. "
        "Within scope, a check of your role's level that finishes within minutes is run now. "
        "A `Not verified` row is for a check "
        "that was tried and failed, with the error, or that cannot be known yet, with what will settle it and the "
        "record that tracks it; ask about any other gap that matters and leave out the rest, without explaining it."
        ])}}
