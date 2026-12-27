"""Decode native apply_patch requests separately from evidence of completed edits."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby
import os
import re

from route_evidence.core import loads

HEADER = re.compile(r"\*\*\* (Add|Update|Delete) File: (.+)")
SUCCESS = "Success. Updated the following files:"
CODEX_OUTPUT = re.compile(r"\A(?:Exit code: 0\nWall time: [0-9]+(?:\.[0-9]+)? seconds\n"
                          r"|Chunk ID: [\w-]+\nWall time: [0-9]+(?:\.[0-9]+)? seconds\nProcess exited with code 0\n"
                          r"(?:Original token count: \d+\n)?)(?:Final output|Output):\n")


MAX_FILE = 4 * 1024 * 1024


def unresolved(response):
    """Overrides a positive-looking body on either the event or the result."""
    return (any(response.get(k) for k in ("error", "is_error", "isError", "interrupted", "is_interrupt",
                                          "cancelled", "canceled", "denied", "pending", "timed_out", "timedOut",
                                          "running", "backgroundTaskId"))
            or response.get("status", "completed") != "completed"
            or response.get("success", True) is not True)


def failed(response, *, envelope=False):
    for part in (response, response.get("metadata", {})):
        if (not isinstance(part, dict) or unresolved(part)
                or ((not envelope or part is not response) and part.get("session_id") is not None)
                or any(type(part[k]) is not int or part[k] != 0
                       for k in ("exit_code", "exitCode") if k in part)):
            return True
    return False


def in_progress(event):
    """A positive progress marker can keep a matching call open, never over a failure."""
    running = False
    response = event.get("tool_response")
    for item in (event, response if isinstance(response, dict) else {}):
        for part in (item, item.get("metadata", {})):
            if not isinstance(part, dict):
                return False
            rest = part.copy()
            if rest.get("status") in ("running", "pending", "in_progress"):
                del rest["status"]
                running = True
            for flag in ("running", "pending"):
                if rest.get(flag) is True:
                    del rest[flag]
                    running = True
            if unresolved(rest) or "exit_code" in rest or "exitCode" in rest:
                return False
    return running


def edited(tool, data, source):
    if tool == "Write":
        return data.get("content")
    edits = data.get("edits") if tool == "MultiEdit" else [data]
    if not isinstance(edits, list):
        return None
    for edit in edits:
        if not isinstance(edit, dict):
            return None
        old, new = edit.get("old_string"), edit.get("new_string")
        if not isinstance(old, str) or not old or not isinstance(new, str):
            return None
        count = source.count(old)
        if not count or (count > 1 and edit.get("replace_all") is not True):
            return None
        if len(source) + count * (len(new) - len(old)) > MAX_FILE:
            return None
        source = source.replace(old, new)
    return source


def _lines(text):
    return (line.rstrip() for line in text.splitlines() if line.strip())


def loses(old, new):
    """Pure additions preserve all old nonblank lines in order, including repeats."""
    remaining = _lines(new)
    return any(line not in remaining for line in _lines(old))


@dataclass(frozen=True)
class Change:
    kind: str
    path: str
    old: str = ""
    new: str = ""
    context: str = ""
    loses_lines: bool = False


def _update(path, body):
    if body and body[-1] == "*** End of File":
        body.pop()
    old, new, context = [], [], []
    lost = False
    for changed, lines in groupby(body, key=lambda line: line.startswith(("-", "+"))):
        if changed:
            removed, added = [], []
            for line in lines:
                target = removed if line.startswith("-") else added
                target.append(line[1:])
            # A line reintroduced beyond unchanged context cannot cover a loss here.
            lost |= loses("\n".join(removed), "\n".join(added))
            old.extend(removed)
            new.extend(added)
        else:
            for line in lines:
                if not line or line.startswith(" "):
                    context.append(line[1:])
                elif line != "@@" and not line.startswith("@@ "):
                    return None
    if not (old or new) or body[-1].startswith("@@"):
        return None
    return Change("Update", path, "\n".join(old), "\n".join(new), "\n".join(context), lost)


def requested(data):
    command = data.get("command") if isinstance(data, dict) else None
    if not isinstance(command, str):
        return ()
    lines = command.replace("\r\n", "\n").removesuffix("\n").split("\n")
    if lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch":
        return ()
    result, seen = [], set()
    i = 1
    while i < len(lines) - 1:
        header = HEADER.fullmatch(lines[i])
        if not header:
            return ()
        kind, path = header.groups()
        key = os.path.normcase(os.path.normpath(path))
        if key in seen or path.strip() != path or not path.isprintable():
            return ()
        seen.add(key)
        i += 1
        start = i
        while i < len(lines) - 1 and not HEADER.fullmatch(lines[i]):
            i += 1
        body = lines[start:i]
        if kind == "Add" and all(line.startswith("+") for line in body):
            change = Change(kind, path, new="\n".join(line[1:] for line in body))
        elif kind == "Delete" and not body:
            change = Change(kind, path)
        elif kind == "Update":
            change = _update(path, body)
            if change is None:
                return ()
        else:
            return ()
        result.append(change)
    return tuple(result)


def changes(data, response):
    if isinstance(response, str) and response.startswith("{"):
        try:
            response = loads(response)
        except (ValueError, RecursionError):
            return ()
    if isinstance(response, dict):
        meta = response.get("metadata", {})
        if failed(response) or any(
                "status" in part or part.get("stderr")
                or any(part[k] != response.get("output") for k in ("output", "stdout") if k in part)
                for part in (response, meta)):
            return ()
        response = response.get("output")
    if not isinstance(response, str):
        return ()
    output = CODEX_OUTPUT.sub("", response.replace("\r\n", "\n"), count=1)
    rows = output.removesuffix("\n").split("\n")
    if rows[0] != SUCCESS:
        return ()
    edits = requested(data)
    status = {"Add": "A", "Update": "M", "Delete": "D"}
    expected = {f"{status[c.kind]} {c.path}" for c in edits}
    return edits if len(rows) == len(edits) + 1 and set(rows[1:]) == expected else ()
