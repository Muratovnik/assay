"""Local diagnostics for one document handed to a named reviewer.

A foreground launch can return after its worker stops. Join only by host
identity, keeping the original lease even on repeated or conflicting events.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import time

from route_evidence.core import digest as key, loads
from route_evidence.pipeline_store import PipelineStore
from route_evidence.route_table import SPAWN
from . import handback, state
from .patches import failed

KIND = "review-v1"
JOB = r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}"
REQUEST = re.compile(rf"^Assay-Review: ({JOB})\r?\n", re.M)
NOTICE = re.compile(r"(R[1-9][0-9]{0,5})=(question|mismatch|limitation)")
REVIEWERS = ("evidence-reviewer", "assay:evidence-reviewer")


def _identifier(value):
    return isinstance(value, str) and value.isprintable() and 0 < len(value) <= 256 and value.strip() == value


def _assignment(event, client):
    data = event.get("tool_input")
    call = event.get("tool_use_id")
    if (event.get("tool_name") not in SPAWN[client]["tools"] or not _identifier(call)
            or event.get("agent_id") is not None or not isinstance(data, dict) or data.get("resume")):
        return
    role, body = ("agent_type", "message") if client == "codex" else ("subagent_type", "prompt")
    message = data.get(body)
    if data.get(role) not in REVIEWERS or not isinstance(message, str) or message.count("Assay-Review:") != 1:
        return
    header = REQUEST.search(message)
    if not header or not (document := message[header.end():]).strip():
        return
    response = event.get("tool_response")
    if isinstance(response, str):
        response = loads(response)
    if not isinstance(response, dict) or failed(event, envelope=True) or failed(response):
        return
    agent = response.get("agent_id", response.get("agentId"))
    if _identifier(agent) and response.get("agentId", agent) == agent:
        return agent, {"job": key(header[1]), "digest": hashlib.sha256(document.encode()).hexdigest(),
                       "call": key(call)}


def _notices(items):
    if not isinstance(items, list) or len(items) > 128:
        return
    notices = {}
    for item in items:
        match = NOTICE.fullmatch(item) if isinstance(item, str) else None
        if not match or match[1] in notices:
            return
        notices[match[1]] = match[2]
    return [{"id": number, "kind": kind} for number, kind in notices.items()]


def _parse(message):
    if (not isinstance(message, str) or len(message) > handback.MAX_REPORT
            or message.count("Assay-Reviewed:") != 1):
        return
    footer = message.rstrip("\r\n").split("\n")[-1]
    match = re.fullmatch(rf"Assay-Reviewed: ({JOB}) full (.+)", footer)
    if not match:
        return
    items = [] if match[2] == "none" else match[2].split(" ")
    if _notices(items) is not None:
        return {"job": key(match[1]), "items": items, "revision": key(message)}


def _report(event, client):
    message = event.get("last_assistant_message")
    if client == "claude":
        deliveries = handback.delivered(event)
        first = next(deliveries, None)
        if first:
            if next(deliveries, None) or (message and "Assay-Reviewed:" in message and first != message):
                return
            message = first
    return _parse(message)


def _store(directory, clock):
    return PipelineStore(Path(directory) / "review-events", clock=clock)


def _keep(tx, record):
    tx.put(KIND, record["id"], record, record["at"] + state.TTL)


def observe(event, client, directory, *, clock=time.time):
    """Observe successful launch results and worker returns. Never interpret the parent's reply."""
    name, session = event.get("hook_event_name"), event.get("session_id")
    if not directory or client not in SPAWN or not _identifier(session):
        return
    scope = key([client, session])
    if name == "PostToolUse":
        assignment = _assignment(event, client)
        if not assignment:
            return
        agent, launch = assignment
        update = {"launch": launch}
    elif name in ("SubagentStart", "SubagentStop"):
        agent = event.get("agent_id")
        if not _identifier(agent) or event.get("agent_type") not in REVIEWERS:
            return
        if name == "SubagentStart":
            update = {"started": True}
        else:
            try:
                report = None if failed(event, envelope=True) else _report(event, client)
            except (OSError, ValueError):
                report = None
            update = {"report": report} if report else {"invalid": True}
    elif name in ("Stop", "SessionEnd", "SessionStart") and event.get("agent_id") is None:
        store = _store(directory, clock)
        if store.path.exists():
            with store.transaction() as tx:
                for record in tx.values(KIND):
                    if (record["scope"] == scope and not record.get("invalid")
                            and (name == "SessionStart" or not {"started", "launch", "report"} <= record.keys())):
                        _keep(tx, {**record, "invalid": True})
        return
    else:
        return

    worker = key([scope, agent])
    with _store(directory, clock).transaction() as tx:
        record = tx.get(KIND, worker)
        if record and record.get("invalid"):
            return
        if "launch" in update:
            for other in tx.values(KIND):
                if other["scope"] == scope and other["id"] != worker and "launch" in other:
                    if any(launch[field] == other["launch"][field] for field in ("job", "call")):
                        _keep(tx, {**other, "invalid": True})
                        update["invalid"] = True
        if not record:
            state.put_bounded(tx, KIND, worker, {"scope": scope, **update}, clock())
        elif any(k in record and record[k] != v for k, v in update.items()):
            _keep(tx, {**record, "invalid": True})
        elif not update.keys() <= record.keys():
            _keep(tx, {**record, **update})


def _unknown(reason):
    return {"status": "unknown", "reason": reason, "notices": []}


def read(directory, *, client, session_id, job_id, digest, clock=time.time):
    """Return structural observations only. Local state cannot prove independent acceptance."""
    if (not directory or client not in SPAWN or not _identifier(session_id) or not _identifier(job_id)
            or not re.fullmatch(JOB, job_id) or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)):
        return _unknown("missing or invalid review identity")
    scope, job = key([client, session_id]), key(job_id)
    try:
        records = _store(directory, clock).snapshot(KIND)
        matches = [r for r in records if r["scope"] == scope and r.get("launch", {}).get("job") == job]
        if len(matches) != 1:
            return _unknown("missing, expired or ambiguous launch")
        record, = matches
        if record["launch"]["digest"] != digest:
            return _unknown("document content changed")
        if record.get("invalid") or record.get("started") is not True or record.get("report", {}).get("job") != job:
            return _unknown("incomplete or conflicting review")
        notices = _notices(record["report"]["items"])
        revision = record["report"].get("revision")
        if notices is None or not isinstance(revision, str) or not re.fullmatch("[0-9a-f]{64}", revision):
            return _unknown("invalid review record")
        return {"status": "observed", "reason": "local reviewer return", "notices": notices,
                "revision": revision}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return _unknown("review store unavailable or invalid")
