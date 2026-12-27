"""Record test creations and remind each agent on its first confirmed test change.

PreToolUse predicts the result without retaining file text. Only a matching
successful PostToolUse can publish the note or establish that a file is new.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import time

from .patches import MAX_FILE, edited as _edited, failed as _failed, loses
from .predicates import SEPARATOR, WRITES, test_file as is_test
from .state import MAX_OWN_RECORDS, put_bounded

RULE = "test-change-note"
SKILL = "code-change"
MAX_EVIDENCE = 80
# Leave headroom for JSON around the hashed keys in a 512 KiB session record.
MAX_KEYS = 6000


def _read(path):
    with open(path, "rb") as stream:
        raw = stream.read(MAX_FILE + 1)
    if len(raw) > MAX_FILE:
        raise ValueError("file too large")
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def _candidate(tool, data, path):
    try:
        try:
            os.lstat(path)
        except FileNotFoundError:
            if tool == "Write" and isinstance(data.get("content"), str):
                return {"created": True, "expected": _key(data["content"].replace("\r\n", "\n"))}
            return None
        if not os.path.isfile(path):
            return None
        old = _read(path)
        if tool == "NotebookEdit":
            if data.get("edit_mode", "replace") in ("replace", "delete"):
                return {"notebook": _key(old)}
            return None
        new = _edited(tool, data, old)
        if isinstance(new, str) and loses(old, new):
            return {"expected": _key(new.replace("\r\n", "\n"))}
    except (OSError, ValueError):
        return None


def _confirmed(event, pending, path):
    response = event.get("tool_response")
    if (event["hook_event_name"] != "PostToolUse" or not isinstance(response, dict)
            or not response or _failed(response) or _failed(event, envelope=True)):
        return False
    reported = response.get("filePath", response.get("notebookPath"))
    if reported is not None and (not isinstance(reported, str) or _full(event, reported) != path):
        return False
    if response.get("type") in ("create", "update") and (response["type"] == "create") != bool(pending.get("created")):
        return False
    try:
        if not os.path.isfile(path):
            return False
        actual = _key(_read(path))
    except (OSError, ValueError):
        return False
    return actual != pending["notebook"] if "notebook" in pending else actual == pending["expected"]


def _full(event, path):
    if not os.path.isabs(path):
        cwd = event.get("cwd")
        if not isinstance(cwd, str) or not os.path.isabs(cwd):
            return None
        path = os.path.join(cwd, path)
    return os.path.normcase(os.path.abspath(path))


def _key(*parts):
    return hashlib.sha256(json.dumps(["test-change", *parts], sort_keys=True).encode()).hexdigest()


def text(name):
    return (f"Assay test note: this call changes or removes existing lines of a test file ({name[:MAX_EVIDENCE]}). "
            f"The assay:{SKILL} report names each existing test the work modified or removed, and why, under its "
            "checks table: `Tests changed: <tests> — <why>`, in Russian `Изменённые тесты:`. "
            "One reminder per agent while the session record lasts.")


def checked(event, names, directory, *, clock=time.time):
    tool, data = event.get("tool_name"), event.get("tool_input")
    name = event.get("hook_event_name")
    if (name not in ("PreToolUse", "PostToolUse", "PostToolUseFailure") or SKILL not in names or not directory
            or not isinstance(tool, str) or tool not in WRITES or not isinstance(data, dict)):
        return {}
    session, agent, call = event.get("session_id"), event.get("agent_id"), event.get("tool_use_id")
    ids = (session, call) if agent is None else (session, call, agent)
    if not all(isinstance(value, str) and 0 < len(value) <= 200 for value in ids):
        return {}
    path = data.get("notebook_path" if tool == "NotebookEdit" else "file_path")
    if not is_test(path) or not (full := _full(event, path)):
        return {}
    candidate = _candidate(tool, data, full) if name == "PreToolUse" else None
    from route_evidence.pipeline_store import PipelineStore
    key = _key(session, event.get("cwd"))
    once, created = _key("agent", agent, event.get("agent_type")), _key("file", full)
    operation = _key(key, once, event.get("prompt_id"), call)
    digest = _key(tool, full, data)
    with PipelineStore(Path(directory) / "test-change", clock=clock).transaction() as tx:
        if tx.get("ended", operation):
            return {}
        pending = tx.get("pending", operation)
        if name == "PreToolUse":
            if pending and pending["input"] == digest:
                return {}
            if pending or not candidate:
                tx.delete("pending", operation)
                put_bounded(tx, "ended", operation, {}, clock())
            else:
                put_bounded(tx, "pending", operation, {**candidate, "input": digest}, clock())
            return {}
        put_bounded(tx, "ended", operation, {}, clock())
        if not pending:
            return {}
        tx.delete("pending", operation)
        if pending["input"] != digest or not _confirmed(event, pending, full):
            return {}
        record = tx.get("session", key)
        if not record and len(tx.values("session")) >= MAX_OWN_RECORDS:
            return {}
        keys = record["keys"] if record else []
        creation = pending.get("created")
        if created in keys or len(keys) >= MAX_KEYS or (not creation and once in keys):
            return {}
        keys.append(created if creation else once)
        put_bounded(tx, "session", key, {"keys": keys}, clock())
        if creation:
            return {}
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": text(SEPARATOR.split(path)[-1])}}
