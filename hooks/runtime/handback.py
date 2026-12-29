"""Hold a Claude subagent's hand-back to the checks its stop would run.

Clients differ in what SubagentStop can change. Run the checks before
SubagentHandback with the proposed report as the final message. Skip a
second check after a successful hand-back in this packet. A retry passes
while its session, worker and prompt key is retained. Without storage the
hold is disabled.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

from .midturn import _identity, _path
from .receipts import Reads
from .reports import packet_entries
from .skill_gate import HANDBACK, delivered_report

TTL = 86_400
MAX_RECORDS = 128
MAX_REPORT = 65_536


def handing_back(event):
    """Whether this is a subagent's PreToolUse of SubagentHandback with a report to check."""
    data = event.get("tool_input")
    return (event.get("hook_event_name") == "PreToolUse" and event.get("tool_name") == HANDBACK
            and isinstance(event.get("agent_id"), str) and isinstance(data, dict)
            and isinstance(data.get("message"), str))


def stop_event(event):
    """The SubagentStop event the stop checks would see if this report ended the turn."""
    return {**event, "hook_event_name": "SubagentStop", "stop_hook_active": False,
            "agent_transcript_path": _path(event), "last_assistant_message": event["tool_input"]["message"][:MAX_REPORT]}


def _key(*parts):
    return hashlib.sha256(json.dumps(["handback-hold", *parts]).encode()).hexdigest()


def pending(event, directory, *, clock=time.time):
    """Whether a refusal is still possible here, so the stop checks are worth running."""
    identity = _identity(event)
    if not directory or identity is None:
        return False
    from route_evidence.pipeline_store import PipelineStore
    with PipelineStore(Path(directory) / "handback-hold", clock=clock).transaction() as tx:
        return not tx.get("hold", _key(*identity))


def held(event, feedback, directory, *, clock=time.time):
    """The refusal of a first hand-back that the stop checks have feedback for, else {}."""
    text = (feedback or {}).get("hookSpecificOutput", {}).get("additionalContext")
    identity = _identity(event)
    if not text or not directory or identity is None:
        return {}
    from route_evidence.pipeline_store import PipelineStore
    key = _key(*identity)
    with PipelineStore(Path(directory) / "handback-hold", clock=clock).transaction() as tx:
        if tx.get("hold", key):
            return {}
        records = tx.values("hold")
        if len(records) >= MAX_RECORDS:
            tx.delete("hold", min(records, key=lambda item: item["at"])["id"])
        now = clock()
        tx.put("hold", key, {"id": key, "at": now}, now + TTL)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Assay held this hand-back once, so the report has not reached the parent yet. The check below "
                "was written for an answer already delivered, so its advice not to repeat the answer does not "
                "apply here:\n" + text + "\nAct on it, then call SubagentHandback again with the complete report, "
                "not only the added lines, corrected where the check changes it. "
                "With the same stored request key, Assay allows the retry.")}}


def delivered(event):
    """Yield the reports with a matching successful result in this worker's packet."""
    path = event.get("agent_transcript_path")
    if event.get("hook_event_name") != "SubagentStop" or not isinstance(path, str) or not path or len(path) > 4_096:
        return
    reads = Reads((), event=event)
    for entry, content in packet_entries(path, reads):
        completed = reads.observe(entry)
        if completed:
            for block in content:
                if message := delivered_report(block, completed):
                    yield message


def handed_back(event):
    """Whether this packet records a completed hand-back, regardless of parent timing."""
    try:
        return next(delivered(event), None) is not None
    except (OSError, ValueError):
        return False
