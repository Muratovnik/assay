"""Claude's session boundary can arrive before the transcript's compaction marker.

All checks of one event share a lazy snapshot of the same bounded record.
Store an offset and a fingerprint, never the path, a line or an authorization.
"""
from __future__ import annotations

from functools import cache
import hashlib
import os
from pathlib import Path
import time

from .events import identity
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


def _matches(stream, length, point):
    return point and point[0] <= length and _tail(stream, point[0]) == point[1]


def _cursor(event, previous=None):
    path = event.get("transcript_path")
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    try:
        with Path(path).expanduser().open("rb") as stream:
            length = stream.seek(0, 2)
            if _matches(stream, length, previous):
                return previous
            return [length, _tail(stream, length)]
    except (OSError, ValueError):
        return None


def reset(tx, key, event, now):
    """Invalidate even a delayed write that started with no snapshot."""
    previous = tx.get(SKILL_SNAPSHOT, key) or {}
    window = {"generation": os.urandom(16).hex()}
    if "start" in previous:
        window["start"] = previous["start"]
    if event["hook_event_name"] == "SessionEnd":
        window["closed"] = True
    elif event.get("source") in {"compact", "clear", "fork", "startup"}:
        # A previous Stop can predate further reads in the discarded context.
        # Only the actual reset or a later prompt can establish the position.
        point = _cursor(event)
        if point or event.get("source") in {"compact", "clear"}:
            window["start"] = point
    put_bounded(tx, SKILL_SNAPSHOT, key, window, now)


def checkpoint(tx, key, event, now):
    """Re-anchor an unknown or replaced journal before the next request."""
    window = tx.get(SKILL_SNAPSHOT, key) or {}
    if "start" not in window or window.get("closed"):
        return
    point = _cursor(event, window["start"])
    if point is not None and point != window["start"]:
        put_bounded(tx, SKILL_SNAPSHOT, key, {"generation": os.urandom(16).hex(), "start": point}, now)


def start(stream, length, event):
    """Old commands remain countable, but cannot supply material to a new context."""
    window = record(event)
    if window.get("closed"):
        return length
    if "start" not in window:
        return 0
    point = window["start"]
    return point[0] if _matches(stream, length, point) else length
