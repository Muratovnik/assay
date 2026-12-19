"""Remind a Claude agent that changes an existing test to name it in its report.

`code-change` asks a report whose work modified or removed existing tests for a
line `Tests changed: <tests> — <why>` under its checks table. The rule is read
when the skill loads and applied when the report is written; nothing named it at
the edit, and reports left it out. On PreToolUse, when an edit tool call removes
or changes a non-blank line of an existing test file, the agent gets one note
naming the file and the line to write. The reply is never read.

The tool input decides: an `Edit` or a `MultiEdit` edit whose `old_string` holds
a non-blank line, counted with its repeats, that its `new_string` lacks; a
`Write` whose content lacks a line of the file on disk; a `NotebookEdit` that
replaces or deletes a cell. A pure addition keeps every old line and gets no note,
and neither does a file created in this session, by any of its agents.

At most one note per session transcript: the main session and each subagent,
kept as one hashed key like the rerun note's. A created file is kept as a hashed
key of the session and its path. It is never a block and runs no model.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import time

from .predicates import SEPARATOR, WRITES, test_file
from .state import put_bounded

RULE = "test-change-note"
SKILL = "code-change"
MAX_FILE = 4 * 1024 * 1024
MAX_EVIDENCE = 80


def _lines(text):
    return Counter(line.rstrip() for line in text.splitlines() if line.strip()) if isinstance(text, str) else Counter()


def _loses(old, new):
    """Whether a non-blank line of `old` is missing from `new`, counted with its repeats."""
    return bool(_lines(old) - _lines(new))


def _changes(tool, data, path):
    """Whether this call removes or changes a line of the existing file at `path`."""
    if tool == "Edit":
        return _loses(data.get("old_string"), data.get("new_string"))
    if tool == "MultiEdit":
        edits = data.get("edits")
        return isinstance(edits, list) and any(
            isinstance(edit, dict) and _loses(edit.get("old_string"), edit.get("new_string")) for edit in edits)
    if tool == "Write":
        try:
            with open(path, "rb") as stream:
                raw = stream.read(MAX_FILE + 1)
        except OSError:
            return False
        return len(raw) <= MAX_FILE and _loses(raw.decode("utf-8", "replace"), data.get("content"))
    # The input does not hold a replaced cell's old source, so a replacement counts as a change.
    return data.get("edit_mode") != "insert"


def _key(*parts):
    return hashlib.sha256(json.dumps(["test-change", *parts]).encode()).hexdigest()


def text(name):
    return (f"Assay test note: this call changes or removes existing lines of a test file ({name[:MAX_EVIDENCE]}). "
            f"The assay:{SKILL} report names each existing test the work modified or removed, and why, under its "
            "checks table: `Tests changed: <tests> — <why>`. This note appears once per agent.")


def checked(event, names, directory, *, clock=time.time):
    """The note for the first edit of this agent that changes an existing test file; else {}.

    A write that creates a test file is recorded instead, so the session's later edits of it stay silent.
    """
    tool, data = event.get("tool_name"), event.get("tool_input")
    if (event.get("hook_event_name") != "PreToolUse" or SKILL not in names or not directory or tool not in WRITES
            or not isinstance(data, dict)):
        return {}
    session, agent = event.get("session_id"), event.get("agent_id")
    if (not isinstance(session, str) or not session or len(session) > 200
            or agent is not None and (not isinstance(agent, str) or not agent or len(agent) > 200)):
        return {}
    path = data.get("notebook_path" if tool == "NotebookEdit" else "file_path")
    cwd = event.get("cwd")
    if not test_file(path) or not (os.path.isabs(path) or isinstance(cwd, str) and os.path.isabs(cwd)):
        return {}
    full = os.path.normcase(os.path.abspath(os.path.join(cwd, path) if not os.path.isabs(path) else path))
    exists = os.path.isfile(full)
    if exists and not _changes(tool, data, full):
        return {}
    from route_evidence.pipeline_store import PipelineStore
    created, once = _key("created", session, full), _key("note", session, agent)
    with PipelineStore(Path(directory) / "test-change", clock=clock).transaction() as tx:
        if not exists:
            put_bounded(tx, "created", created, {}, clock())
            return {}
        if tx.get("created", created) or tx.get("note", once):
            return {}
        put_bounded(tx, "note", once, {}, clock())
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text(SEPARATOR.split(path)[-1])}}
