"""Point a Claude agent that keeps rerunning one scenario at code-change's diagnostic reproducers.

A run that fails on a new setup error each time looks like progress: every
result differs, so a loop detector that waits for identical errors or a non-zero
exit stays silent. The reference already says when repeated runs should give way
to tracing the consumer's prerequisites; in the observed loops it was not open.
On PreToolUse, when a shell call runs the same script or test command for the
fifth time since the owner's last message and the reference was not read since
the latest compaction, the agent gets one note naming it. An observed edit
to a named input or a new owner message starts the count again. A compaction
or background task notification does not.

At most one note per scenario, owner message and agent, kept as one hashed key like
the mid-turn note's. It is never a block and runs no model.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import posixpath
import re
import shlex
import time

from . import receipts
from .midturn import SHELLS, _path
# What a command line runs is decided in predicates, which the hook entry reads before loading this module.
from .predicates import MAX_COMMAND, SEGMENT, TAIL, WRITES, signature
from .skill_gate import _lines, _prompt

RULE = "rerun-diagnostic-reproducer"
RULES = (RULE,)
SKILL, REFERENCE = "code-change", "diagnostic-reproducer.md"
THRESHOLD = 5
TTL = 86_400
MAX_RECORDS = 128
MAX_EVIDENCE = 80
# A redirection can precede more arguments. Ignore only a trailing output target and pipe.
OUTPUT = re.compile(r"""\s*(?:[0-9*]?>>?\s*(?:"[^"]*"|'[^']*'|[^\s|]+)\s*)?(?:2>&1\s*)?(?:\|.*)?""")


def _resolve(cwd, path):
    path = path.replace("\\", "/")
    if not re.match(r"^[A-Za-z]:/", path):
        path = posixpath.join(cwd.replace("\\", "/"), path)
    path = posixpath.normpath(path)
    return path.casefold() if re.match(r"^(?:[A-Za-z]:/|//)", path) else path


@dataclass(frozen=True)
class Scenario:
    key: str
    label: str
    cwd: str
    invocation: str

    def inputs(self):
        """Explicit targets and named modules. No access to files named by the command."""
        try:
            tokens = [token.strip("'\"") for token in shlex.split(self.invocation, posix=False)]
        except ValueError:
            return set(), None
        paths = {_resolve(self.cwd, token.split("::")[0]) for token in tokens}
        paths.update(_resolve(self.cwd, token.replace(".", "/") + ".py") for token in tokens
                     if re.fullmatch(r"[\w-]+(?:\.[\w-]+)*", token))
        docs = _resolve(self.cwd, ".").rstrip("/") + "/" if "--docs" in tokens else None
        return paths, docs

    def changed(self, path, cwd):
        """A successful write to an explicit path, a named test module or a document under --docs."""
        if not isinstance(path, str) or not path or (cwd is not None and not isinstance(cwd, str)):
            return False
        paths, docs = self.inputs()
        target = _resolve(cwd or self.cwd, path)
        return target in paths or bool(docs and target.startswith(docs) and target.endswith(".md"))


def scenario(command, cwd, tool):
    """Keep the original invocation for comparison. The short signature is only for display."""
    if (not isinstance(command, str) or len(command) > MAX_COMMAND or "<<" in command
            or not isinstance(cwd, str) or not cwd or len(cwd) > 4096):
        return None
    offset = 0
    for boundary in SEGMENT.finditer(command + "\n"):
        part = command[offset:boundary.start()]
        label = signature(part)
        if label:
            tail = TAIL.search(part)
            end = boundary.start()
            if tail and OUTPUT.fullmatch(tail[0]):
                end = offset + tail.start()
            # A quoted separator can be an argument. Keep the whole command when unsure.
            invocation = command[:end].strip()
            if any(invocation.count(quote) % 2 for quote in ("'", '"')):
                invocation = command
            return Scenario(_key(tool, cwd, invocation), label, cwd, part[:end - offset])
        offset = boundary.end()
    return None


def _owner(entry, content):
    """A message the owner typed, unlike a task notification, a peer's message or a compaction summary."""
    if not _prompt(entry, content):
        return False
    if "turnOrigin" in entry:
        return entry["turnOrigin"] == "human"
    if "promptSource" in entry:
        return entry["promptSource"] != "system"
    text = content if isinstance(content, str) else " ".join(
        block.get("text", "") for block in content if isinstance(block, dict) and isinstance(block.get("text"), str))
    return not text.lstrip().startswith("<task-notification>")


def _completed(content, kind, current, results):
    """Pair calls with subsequent results in a newest-first scan. A refused call never ran."""
    for block in reversed(content):
        if not isinstance(block, dict):
            continue
        if kind == "user" and block.get("type") == "tool_result":
            ident, output = block.get("tool_use_id"), block.get("content")
            if isinstance(ident, str) and ident and ident != current:
                error = block.get("is_error", False)
                if error is False or (error is True and isinstance(output, str)
                                      and re.match(r"Exit code:?\s+-?\d+\b", output)):
                    results[ident] = not error
        if kind == "assistant" and block.get("type") == "tool_use":
            ident, tool, data = block.get("id"), block.get("name"), block.get("input")
            if isinstance(ident, str) and ident in results and isinstance(tool, str) and isinstance(data, dict):
                yield ident, tool, data, results.pop(ident)


def scan(path, wanted, current=None, *, event=None):
    """(earlier runs of wanted, reference read, owner message id) from a transcript's tail, or None.

    Runs are counted back to the owner's last message, across compactions; the
    reference counts as read only after the latest compaction.
    """
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    reads = receipts.Reads({(SKILL, REFERENCE)}, event=event)
    results, counted = {}, set()
    owner, in_request, counting, reading = None, True, True, True
    try:
        for raw in _lines(path):
            try:
                entry = json.loads(raw) if raw.strip() else None
            except ValueError:
                continue
            # A message from the owner resets every tree. Each run carries its own directory.
            if not isinstance(entry, dict) or not reads.owns(entry, check_cwd=False):
                continue
            kind = entry.get("type")
            if kind == "system" and entry.get("subtype") == "compact_boundary":
                reading = False
            if reading:
                reads.observe(entry)
            message = entry.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if kind == "user" and in_request and isinstance(content, (str, list)) and _owner(entry, content):
                in_request = counting = False
                owner = entry.get("promptId") or entry.get("uuid")
                owner = owner if isinstance(owner, str) and len(owner) <= 200 else None
            if not in_request and not reading:
                break
            if not counting or not isinstance(content, list):
                continue
            for ident, tool, data, ok in _completed(content, kind, current, results):
                if tool in WRITES and ok and wanted.changed(data.get("file_path"), entry.get("cwd")):
                    counting = False
                    break
                if tool in SHELLS:
                    prior = scenario(data.get("command"), entry.get("cwd"), tool)
                    if prior and prior.key == wanted.key:
                        counted.add(ident)
    except (OSError, ValueError):
        return None
    return len(counted), (SKILL, REFERENCE) in (reads.confirmed | reads.supplied), owner


def _identity(event):
    session, agent = event.get("session_id"), event.get("agent_id")
    if not isinstance(session, str) or not session or len(session) > 200:
        return None
    if agent is not None and (not isinstance(agent, str) or not agent or len(agent) > 200):
        return None
    return "claude", session, agent


def _key(*parts):
    return hashlib.sha256(json.dumps(["rerun-note", *parts]).encode()).hexdigest()


def text(wanted, number, *, uncertain=False):
    if uncertain:
        return (f"Assay rerun note: {number - 1} matching attempts returned output in this turn. "
                "Check their actual status and what changed before repeating. "
                f"For tracing prerequisites see {SKILL}/references/{REFERENCE}.")
    return (f"Assay rerun note: this call is run {number} of the same scenario ({wanted[:MAX_EVIDENCE]}) since the "
            f"owner's last message. The assay:{SKILL} reference references/{REFERENCE} governs when repeated runs "
            "should give way to tracing the consumer's prerequisites. Delivery in this context is unconfirmed.")


def checked(event, rules, names, directory, *, clock=time.time):
    """The note for a shell call that reruns one scenario a fifth time while the reference is unread; else {}."""
    if (event.get("hook_event_name") != "PreToolUse" or RULE not in rules or SKILL not in names or not directory
            or event.get("tool_name") not in SHELLS or not isinstance(event.get("tool_input"), dict)):
        return {}
    identity = _identity(event)
    wanted = scenario(event["tool_input"].get("command"), event.get("cwd"), event["tool_name"])
    if identity is None or wanted is None:
        return {}
    found = scan(_path(event), wanted, event.get("tool_use_id"), event=event)
    if not found:
        return {}
    runs, read, owner = found
    return note(identity, owner, wanted, runs, read, directory, clock=clock)


def note(identity, owner, wanted, runs, read, directory, *, clock=time.time):
    """Issue one reminder for the client's identified caller and matching prior runs."""
    if read or runs + 1 < THRESHOLD:
        return {}
    from route_evidence.pipeline_store import PipelineStore
    key = _key(*identity, owner, wanted.key)
    with PipelineStore(Path(directory) / "rerun-note", clock=clock).transaction() as tx:
        if tx.get("note", key):
            return {}
        records = tx.values("note")
        if len(records) >= MAX_RECORDS:
            tx.delete("note", min(records, key=lambda item: item["at"])["id"])
        now = clock()
        tx.put("note", key, {"id": key, "at": now}, now + TTL)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text(wanted.label, runs + 1)}}
