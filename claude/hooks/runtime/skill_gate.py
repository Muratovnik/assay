"""Hold a Claude turn or subagent report to the Assay skills it announces; never route, authorize or launch work.

At Stop the bounded transcript tail supplies announcements and attributed
material in the current context. Only an unchanged snapshot can supply the
next prompt's optional hint. Earlier attempts, names and stale snapshots
cannot satisfy this gate or another check.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import time

from .activation import relay
from . import claude_context, receipts
from .receipts import prompt as _prompt
from .events import identity
from .state import SKILL_SNAPSHOT, put_bounded

MAX_SCAN = 4_096
# Bytes read back from the end of a transcript, in blocks.
MAX_TRANSCRIPT = 16 * 1024 * 1024
BLOCK = 256 * 1024
# The previous format, a leading "Assay: name, name" line, still counts.
LEGACY = re.compile(r"^[\W_]*assay[\W_]*:[\W_]*(.*)$", re.I)
CODE_SPAN = re.compile(r"`([^`\n]+)`")
QUALIFIED = re.compile(r"assay:([a-z][a-z0-9-]{0,63})(?![\w-])")
NAME = receipts.NAME
# A span a negation governs is a mention, not an announcement: "I did not use `assay:x`", "без навыка
# `assay:x`", "Not loaded: `assay:x`, `assay:y`", "`assay:x` does not apply", «навык `assay:x` здесь не нужен».
# The negation stands in the span's clause, at most two words before or after it; after it only a verb's
# negation counts, so "Using `assay:x` without touching the API" stays an announcement. Spans listed together
# share a reading. A description with no negation still reads as an announcement.
NEGATIONS = frozenset({"not", "no", "never", "without", "nor", "neither", "cannot", "instead", "except", "skip",
                       "skipped", "skipping", "не", "ни", "нет", "без", "вместо", "кроме"})
TRAILING_NEGATIONS = frozenset({"not", "never", "cannot", "не", "нет", "ни"})
# "Not only", «не только»: a negation these follow negates nothing.
LIMITERS = frozenset({"only", "just", "merely", "только", "лишь", "просто"})
JOINS = frozenset({"and", "or", "plus", "и", "или"})
REACH = 3
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
SENTENCE_END = re.compile(r"[.;!?]")
# A colon ends the clause after a span, and before one only when words follow it: "Not loaded: `assay:x`"
# lists what it negates.
LEAD_END = re.compile(r"[.;!?,—]")
TAIL_END = re.compile(r"[.;!?,:—]")
# The host channel through which a subagent may deliver its report.
HANDBACK = "SubagentHandback"
# A continued turn still ends on text, so a rule against reporting "nothing changes" would leave a change
# as the only thing to write. This gives that result a form that names and claims nothing. Not for a
# subagent: what it writes next may be all its parent receives.
UNCHANGED = ("The answer already given stands. Finding nothing to change is a normal result: a few words in the "
             "reply's language saying the answer is unchanged then close the turn. Naming the skill or reference or "
             "saying the work complies gives the user nothing, and nothing needs changing only to show the check "
             "had an effect. ")




def _words(text):
    return [word.lower() for word in WORD.findall(text)]


def _negated(words, negations, window):
    """Whether a negation that no "only" follows stands in the window of these words."""
    pairs = list(zip(words, [*words[1:], ""]))[window]
    return any((word in negations or word.endswith(("n't", "n’t"))) and following not in LIMITERS
               for word, following in pairs)


def _announced_spans(line):
    """Names in a line's `assay:<name>` code spans that no negation governs, in order."""
    spans = [(span, tokens) for span in CODE_SPAN.finditer(line)
             if (tokens := [match[1] for match in QUALIFIED.finditer(span[1])])]
    negated, before = [], None
    for index, (span, _) in enumerate(spans):
        lead = line[spans[index - 1][0].end() if index else 0:span.start()]
        clause = LEAD_END.split(lead)[-1]
        words = _words(clause.rsplit(":", 1)[-1]) or _words(clause)
        listed = before is not None and not SENTENCE_END.search(lead) and (not words or words[-1] in JOINS)
        if not listed:
            before = _negated(words, NEGATIONS, slice(-REACH, None))
        negated.append(before)
    after = False
    for index in reversed(range(len(spans))):
        gap = line[spans[index][0].end():spans[index + 1][0].start() if index + 1 < len(spans) else len(line)]
        listed = index + 1 < len(spans) and not SENTENCE_END.search(gap) and set(_words(gap)) <= JOINS
        if not listed:
            after = _negated(_words(TAIL_END.split(gap)[0]), TRAILING_NEGATIONS, slice(0, REACH))
        negated[index] = negated[index] or after
    return [token for (_, tokens), off in zip(spans, negated) if not off for token in tokens]


def declared(text, names):
    """Skills a message's first line announces: `assay:<name>` in code spans, or the legacy "Assay:" line.

    A span a negation governs is not announced (see NEGATIONS).
    """
    if not isinstance(text, str):
        return []
    line = next((line.strip() for line in text[:MAX_SCAN].splitlines() if line.strip()), "")
    tokens = _announced_spans(line)
    if not tokens and any(QUALIFIED.search(span) for span in CODE_SPAN.findall(line)):
        return []  # Every span was a negated mention; the legacy line cannot apply.
    legacy = None if tokens else LEGACY.match(line)
    if legacy:
        names_found = (NAME.fullmatch(token.strip(".*`'\"")) for token in re.split(r"[\s,;()]+", legacy[1]))
        tokens = [name[1] for name in names_found if name]
    found = []
    for token in tokens:
        if token in names and token not in found:
            found.append(token)
    return found


def _lines(path, event):
    """Complete transcript lines, newest first, from at most MAX_TRANSCRIPT trailing bytes."""
    with Path(path).expanduser().open("rb") as stream:
        position = stream.seek(0, 2)
        start = claude_context.start(stream, position, event)
        end = position
        floor, rest = max(0, position - MAX_TRANSCRIPT), b""
        while position > floor:
            size = min(BLOCK, position - floor)
            position -= size
            stream.seek(position)
            parts = (stream.read(size) + rest).split(b"\n")
            rest = parts.pop(0)
            for line in reversed(parts):
                end -= len(line)
                if start and end < start:
                    yield None
                    start = 0
                yield line
                end -= 1
        if floor == 0:
            if start:
                yield None
            yield rest  # A line cut by the byte bound is incomplete and skipped.


def _scoped_entries(path, reads, *, history=False):
    """Match one turn at a time. Reruns alone track commands across directories and compactions."""
    turn = receipts.Turn()
    relayed = False
    worker = bool(reads.event.get("agent_id"))
    for raw in _lines(path, reads.event):
        try:
            if raw is None:
                # The hook observed a boundary not yet present in the journal.
                entry = {"type": "system", "subtype": "compact_boundary"}
            else:
                entry = json.loads(raw) if raw.strip() else None
        except ValueError:
            continue
        if not isinstance(entry, dict) or not reads.owns(entry, check_cwd=False):
            continue
        kind = entry.get("type")
        compact = kind == "system" and entry.get("subtype") == "compact_boundary"
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        boundary = kind == "user" and (_prompt(entry, content) or (worker and receipts.packet(entry, content)))
        if kind == "user" and not worker:
            if _tool_result(content):
                relayed = False
            elif _relayed_entry(entry, content):
                relayed = True
        if boundary or compact or (kind == "assistant" and relayed):
            yield from turn.paired()
            reads.current_turn = False
            turn = receipts.Turn()
            relayed = False
            if compact and not history:
                reads.whole = True
                return
            if boundary or compact:
                yield entry, content
                continue
        if history or reads.in_directory(entry):
            turn.add(entry, content, reads.event.get("tool_use_id"))
    yield from turn.paired()
    reads.whole = Path(path).expanduser().stat().st_size <= MAX_TRANSCRIPT


# The origins Claude Code gives the prompt entries it relays.
RELAYED_ORIGINS = frozenset({"task-notification", "peer"})


def delivered_report(block, completed):
    """Report carried by a hand-back with a matching successful result in its own packet."""
    if (isinstance(block, dict) and block.get("type") == "tool_use"
            and block.get("name") == HANDBACK and block.get("id") in completed):
        data = block.get("input")
        message = data.get("message") if isinstance(data, dict) else None
        if isinstance(message, str) and message.strip():
            return message
    return None


def _relayed_entry(entry, content):
    """Whether a user entry is a message the client relayed: a notification, a hand-back or a peer's message."""
    origin = entry.get("origin")
    if isinstance(origin, dict) and isinstance(origin.get("kind"), str) and origin["kind"] in RELAYED_ORIGINS:
        return True
    if not isinstance(content, (str, list)):
        return False
    text = content if isinstance(content, str) else next(
        (block.get("text") for block in content or [] if isinstance(block, dict) and block.get("type") == "text"), None)
    return relay(text) is not None


def _tool_result(content):
    return isinstance(content, list) and any(isinstance(block, dict) and block.get("type") == "tool_result"
                                             for block in content)


def transcript(path, names, *, event, loads_needed=lambda announced, loaded: True):
    """Announcements and delivery evidence up to the latest compaction in this recipient's transcript.

    A relayed message after a reply opens another turn. One that follows a
    tool result arrived inside a running turn. Neither is evidence of a load.
    """
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    reads = receipts.Reads({(name, None) for name in names}, event=event)
    announced, in_turn = [], True
    try:
        for entry, content in _scoped_entries(path, reads):
            kind = entry.get("type")
            reads.observe(entry)
            if in_turn and not reads.current_turn:
                in_turn = False
                if not loads_needed(announced, reads.available):
                    break
            if not in_turn or kind != "assistant" or not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("name") == HANDBACK:
                    data = block.get("input")
                    if isinstance(data, dict):
                        announced += declared(data.get("message"), names)
                elif block.get("type") == "text":
                    announced += declared(block.get("text"), names)
    except (OSError, ValueError):
        return None
    return list(dict.fromkeys(announced)), reads


def _snapshot(path, event):
    role = event.get("agent_type")
    if role is not None and (not isinstance(role, str) or not role or len(role) > 4_096):
        return None
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    try:
        stat = Path(path).expanduser().stat()
    except (OSError, ValueError):
        return None
    return hashlib.sha256(json.dumps([role, path, stat.st_ino, stat.st_size, stat.st_mtime_ns]).encode()).hexdigest()


def loaded(event, names, directory, *, clock=time.time):
    """A prompt may reuse a Stop snapshot only while both transcript and skill bodies still match."""
    key = identity(event, "claude")
    path = event.get("transcript_path")
    stamp = _snapshot(path, event)
    if not key or not stamp:
        return []
    try:
        event = claude_context.bind(event, directory, clock=clock)
        record = claude_context.record(event)
        if record and record.get("snapshot") == stamp:
            # Matching metadata is only a reason to check. A replacement of
            # the same length can preserve the modification time as well.
            wanted = set(record["skills"]).intersection(names)
            scan = transcript(path, wanted, event=event, loads_needed=lambda _, found: not wanted <= found)
            if scan and stamp == _snapshot(path, event):
                return sorted(name for name, revision in scan[1].revisions.items()
                              if revision == record["skills"][name])
    except Exception:
        pass  # The hint is optional.
    return []


def _remember(directory, key, stamp, skills, clock, event):
    from route_evidence.pipeline_store import PipelineStore
    window = claude_context.record(event)
    record = {**window, "snapshot": stamp, "skills": skills}
    with PipelineStore(Path(directory), clock=clock).transaction() as tx:
        current = tx.get(SKILL_SNAPSHOT, key) or {}
        if current.get("closed") or current.get("generation") != window.get("generation"):
            return
        put_bounded(tx, SKILL_SNAPSHOT, key, record, clock())


def apply(event, names, directory, *, clock=time.time):
    """Return one advisory on unconfirmed delivery. Never treat a request as its result."""
    name, key = event.get("hook_event_name"), identity(event, "claude")
    if not isinstance(event.get("session_id"), str) or not event["session_id"]:
        return {}
    if name not in {"Stop", "SubagentStop"} or event.get("stop_hook_active"):
        return {}
    if (name == "SubagentStop") != bool(event.get("agent_id")):
        return {}
    announced = declared(event.get("last_assistant_message"), names)
    event = claude_context.bind(event, directory, clock=clock)
    path = event.get("agent_transcript_path") if name == "SubagentStop" else event.get("transcript_path")
    stamp = _snapshot(path, event) if name == "Stop" else None
    scan = transcript(path, names, event=event,
                      loads_needed=lambda turn, found: any(skill not in found for skill in [*announced, *turn]))
    known = set()
    if scan:
        announced = list(dict.fromkeys([*announced, *scan[0]]))
        known = scan[1].available
        if key and stamp and known and stamp == _snapshot(path, event):
            try:
                _remember(directory, key, stamp, scan[1].revisions, clock, event)
            except Exception:
                pass  # Prompt hints never decide a stop.
    missing = [skill for skill in announced if skill not in known]
    if not missing:
        return {}
    listed = ", ".join(missing)
    who = "this subagent" if name == "SubagentStop" else "this session"
    closing = ("The answer already given stands. One short line is enough when nothing changes, "
               "otherwise only the corrections that would change the user's code, conclusions or decisions, without "
               "repeating the answer or the announcement." if name == "SubagentStop" else
               UNCHANGED + "Only corrections that would change the user's code, conclusions or decisions need more, "
               "without repeating the answer or the announcement.")
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": (
        f"Assay skill gate: this turn announces {listed}. Delivery of the current text to {who} is unconfirmed. "
        "Use what is already available. Check the work against the applicable guidance, opening only missing "
        "material. A mention alone needs no load. " + closing)}}
