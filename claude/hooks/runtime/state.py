"""Bounded plugin records in the existing transactional rendezvous store.

No prompts, transcripts, tool arguments, task database or second store engine.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

from .activation import context, continuation_request, relayed, skill_check
from .events import event_key, identity

TTL = 24 * 3600
MAX_OWN_RECORDS = 128
SKILL_SNAPSHOT = "hook-skill-snapshot"


def put_bounded(tx, kind, key, payload, now):
    if not tx.get(kind, key) and len(records := tx.values(kind)) >= MAX_OWN_RECORDS:
        oldest = min(records, key=lambda item: item["at"])
        tx.delete(kind, oldest["id"])
    tx.put(kind, key, {**payload, "id": key, "at": now}, now + TTL)


def apply(event, client, decision, rules, fingerprint, directory, *, outcome=None, loaded=(),
          review=False, clock=time.time):
    from route_evidence.pipeline_store import PipelineStore
    key = identity(event, client)
    if key is None:
        return decision
    now, name = clock(), event["hook_event_name"]
    delivery = event_key(event, client)
    # Native delivery identity is independent of inference and rule revisions.
    # Check it before changing context, including for prompts with no hint.
    seen = hashlib.sha256(json.dumps([key, delivery]).encode()).hexdigest() if delivery else None
    if outcome is not None:
        decision = {"rule_ids": [], "context": ""}
    elif client == "claude" and name in {"PreToolUse", "Stop", "SubagentStop"} and not decision["context"]:
        # Only a Codex compaction leaves a restore for a tool call, and only a reply with
        # context is recorded as seen, so this call has nothing to read or write.
        return decision
    with PipelineStore(Path(directory), clock=clock).transaction() as tx:
        # A restart or compaction invalidates even an otherwise identical
        # transcript snapshot. Keep this reset atomic with the context change.
        if client == "claude" and name in {"SessionStart", "SessionEnd"}:
            from . import claude_context
            claude_context.reset(tx, key, event, now)
        duplicate = bool(seen and tx.get("hook-seen", seen))
        if duplicate:
            decision = {"rule_ids": [], "context": ""}
        elif name == "SessionEnd":
            # Deduplication expires independently; no broad delete by parent
            # session, which would destroy a different agent's current context.
            tx.delete("hook-context", key)
        elif name == "UserPromptSubmit" and outcome is None and not relayed(event.get("prompt")):
            if client == "claude":
                from . import claude_context
                claude_context.checkpoint(tx, key, event, now)
            # A relayed report or notification is no request, so the owner's suggestion stays.
            previous = tx.get("hook-context", key)
            if (not decision["rule_ids"] and continuation_request(event.get("prompt"))
                    and previous and previous["fingerprint"] == fingerprint):
                # Preserve a live suggestion, not task state or authorization.
                # Explicit tasks/modifiers still replace it, including no-match.
                retained = [identifier for identifier in previous["rules"]
                            if any(rule["id"] == identifier for rule in rules)][:2]
                restored = (context(retained, rules, restored=True), skill_check(rules, client=client, loaded=loaded))
                decision = {"rule_ids": retained, "context": "\n".join(part for part in restored if part)}
            put_bounded(tx, "hook-context", key, {"rules": decision["rule_ids"], "fingerprint": fingerprint}, now)
        elif name == "PostCompact":
            # Codex accepts common output only, not additionalContext here.
            previous = tx.get("hook-context", key)
            if previous and previous["fingerprint"] == fingerprint:
                put_bounded(tx, "hook-context", key, {**previous, "pending_restore": True}, now)
            decision = {"rule_ids": [], "context": ""}
        elif name == "PreToolUse" and outcome is None:
            previous = tx.get("hook-context", key)
            if previous and previous["fingerprint"] == fingerprint and previous.get("pending_restore"):
                names = ", ".join(r["skill"].split("/", 1)[1] for r in rules if r["id"] in previous["rules"])
                if names:
                    decision = {"rule_ids": previous["rules"], "context": decision["context"] +
                        f" Previous request suggested {names}; recheck relevance after compaction."}
                put_bounded(tx, "hook-context", key, {**previous, "pending_restore": False}, now)
        elif name == "SessionStart" and outcome is None and event.get("source") in {"resume", "compact"}:
            previous = tx.get("hook-context", key)
            if previous and previous["fingerprint"] == fingerprint:
                restored = context(previous["rules"], rules, restored=True)
                decision = {"rule_ids": previous["rules"], "context":
                            "\n".join(part for part in (decision["context"], restored) if part)}
                # SessionStart(compact) can deliver the hint before the next
                # tool. Do not replay it again through the PostCompact fallback.
                if previous.get("pending_restore"):
                    put_bounded(tx, "hook-context", key, {**previous, "pending_restore": False}, now)
        elif name == "SessionStart" and event.get("source") in {"startup", "clear", "fork"}:
            tx.delete("hook-context", key)
        if client == "codex" and outcome is None and (not duplicate or name == "PreToolUse"):
            from . import codex_turn
            codex_turn.observe(tx, key, now, event, rules, fingerprint, decision, review=review, duplicate=duplicate)
        # A guard response takes precedence over context. Do not consume an
        # undelivered hint (or its deduplication key) when a guard owns the reply.
        if seen and not duplicate and outcome is None and (name == "UserPromptSubmit" or decision["context"]):
            put_bounded(tx, "hook-seen", seen, {}, now)
    return decision
