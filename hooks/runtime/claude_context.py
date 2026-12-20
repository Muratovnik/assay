"""Claude's session boundary can arrive before the transcript's compaction marker.

All checks of one event share a lazy snapshot of the same bounded record.
Store an offset and a fingerprint, never the path, a line or an authorization.
"""
from __future__ import annotations

from functools import cache
import hashlib
import json
import os
from pathlib import Path
import time

from .events import identity
from .receipts import prompt
from .state import SKILL_SNAPSHOT, put_bounded

# A key that cannot be supplied by a client event.
_WINDOW = object()


def bind(event, directory, *, clock=time.time):
    """Read only for a consumer that actually opens this recipient's journal."""
    key = identity(event, "claude")
    if _WINDOW in event or not directory or not key or event.get("agent_id"):
        return event

    @cache
    def load():
        from route_evidence.pipeline_store import PipelineStore
        with PipelineStore(Path(directory), clock=clock).transaction() as tx:
            return tx.get(SKILL_SNAPSHOT, key) or {}

    return {**event, _WINDOW: load}


def record(event):
    return event[_WINDOW]() if _WINDOW in event else {}


def _tail(stream, length):
    stream.seek(max(0, length - 512))
    return hashlib.sha256(stream.read(min(length, 512))).hexdigest()


def cursor(event):
    path = event.get("transcript_path")
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    try:
        with Path(path).expanduser().open("rb") as stream:
            length = stream.seek(0, 2)
            return [length, _tail(stream, length)]
    except (OSError, ValueError):
        return None


def reset(tx, key, event, now):
    """Invalidate even a delayed write that started with no snapshot."""
    previous = tx.get(SKILL_SNAPSHOT, key) or {}
    window = {"generation": os.urandom(16).hex()}
    if "start" in previous:
        window["start"] = previous["start"]
    if "end" in previous:
        window["end"] = previous["end"]
    if event["hook_event_name"] == "SessionEnd":
        window["closed"] = True
    elif event.get("source") in {"compact", "clear", "fork", "startup"}:
        # A late marker must not be required. Fall back to the last observed
        # end if the client omitted the path on this particular event.
        end = cursor(event) or previous.get("end")
        if end or event.get("source") in {"compact", "clear"}:
            window["start"] = end
    put_bounded(tx, SKILL_SNAPSHOT, key, window, now)


def checkpoint(tx, key, event, now):
    """Anchor a reset whose original event had no usable transcript."""
    window = tx.get(SKILL_SNAPSHOT, key) or {}
    if "start" in window and window["start"] is None and (point := cursor(event)):
        put_bounded(tx, SKILL_SNAPSHOT, key, {**window, "start": point}, now)


def _unpositioned(stream, length, limit):
    """Without a matching checkpoint, require an explicit compact boundary."""
    position = length
    floor = max(0, length - limit)
    stream.seek(floor)
    latest = None
    for line in reversed(stream.read(length - floor).splitlines(keepends=True)):
        position -= len(line)
        if floor and position == floor:
            break
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        if entry.get("type") == "system" and entry.get("subtype") == "compact_boundary":
            return position + len(line)
        message = entry.get("message")
        if entry.get("type") == "user" and isinstance(message, dict) and prompt(entry, message.get("content")):
            if latest is not None:
                break
            latest = position
    return length


def start(stream, length, event, limit):
    """Old commands remain countable, but cannot supply material to a new context."""
    window = record(event)
    if window.get("closed"):
        return length
    if "start" not in window:
        return 0
    point = window["start"]
    if point and point[0] <= length and _tail(stream, point[0]) == point[1]:
        return point[0]
    return _unpositioned(stream, length, limit)
