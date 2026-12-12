"""Inspect captured native events without treating model self-reports as evidence.

Claude Skill tool success is observable in stream-json. The supported Codex
JSON projection has command events, not a stable skill-activation receipt; it
is deliberately reported as unverified rather than guessed from shell text.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

if __package__:
    from .command_receipt import verify, digest
else:
    from command_receipt import verify, digest


SHORT_SKILL_NAME = re.compile(r"[a-z][a-z0-9-]{0,63}")


def _identifier(value: Any) -> bool:
    return isinstance(value, str) and bool(value) and not any(c.isspace() for c in value)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _read_events(text: str, client: str) -> list[dict[str, Any]]:
    records = []
    session_id = None
    for index, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line, object_pairs_hook=_unique_object)
        except ValueError as error:
            raise ValueError(f"invalid native event at line {index}: {error}") from error
        if not isinstance(record, dict) or not _identifier(record.get("type")):
            raise ValueError(f"invalid native event at line {index}")
        if client == "claude" and "session_id" in record:
            explicit_id = record["session_id"]
            if not _identifier(explicit_id) or session_id not in (None, explicit_id):
                raise ValueError(f"invalid or conflicting session_id at line {index}")
            session_id = explicit_id
        records.append(record)
    if not records:
        raise ValueError("empty native trace")
    return records


def _skill_spellings(name: str, exact: bool) -> set[str]:
    if not exact and SHORT_SKILL_NAME.fullmatch(name):
        return {name, f"assay:{name}"}
    return {name}


def inspect_events(text: str, *, client: str, required: tuple[str, ...] = (),
                   forbidden: tuple[str, ...] = (), exact_skill_names: bool = False) -> dict[str, Any]:
    if not all(_identifier(name) for name in (*required, *forbidden)):
        raise ValueError("skill conditions require nonempty names without whitespace")
    if client not in ("codex", "claude"):
        raise ValueError("invalid client")
    required_names = {name: _skill_spellings(name, exact_skill_names) for name in required}
    forbidden_names = {spelling for name in forbidden
                       for spelling in _skill_spellings(name, exact_skill_names)}
    if any(spellings & forbidden_names for spellings in required_names.values()):
        raise ValueError("required and forbidden skill conditions overlap")
    records = _read_events(text, client)
    calls: dict[tuple[str | None, str], dict[str, Any]] = {}
    completed = False
    errors = []
    if client == "claude":
        for record in records:
            parent = record.get("parent_tool_use_id")
            if parent is not None and not _identifier(parent):
                raise ValueError("invalid native parent_tool_use_id")
            if record["type"] == "result" and parent is None:
                # Accept minimal records, but a limit or execution error cannot
                # imply success just because is_error is false.
                success = record.get("subtype", "success") == "success"
                completed = success and record.get("is_error") is False
                if record.get("is_error"):
                    errors.append("native result is_error")
                elif not success:
                    errors.append("native result subtype was not success")
            if record["type"] not in ("assistant", "user"):
                continue
            # A result from an earlier turn cannot complete a later message.
            if parent is None:
                completed = False
            message = record.get("message")
            if not isinstance(message, dict):
                raise ValueError("malformed native message")
            content = message.get("content")
            if isinstance(content, str):
                continue
            if not isinstance(content, list):
                raise ValueError("malformed native message content")
            result_ids: set[str] = set()
            for block in content:
                if not isinstance(block, dict) or not _identifier(block.get("type")):
                    raise ValueError("malformed native content block")
                if block.get("type") == "tool_use":
                    if record["type"] != "assistant" or message.get("role", "assistant") != "assistant":
                        raise ValueError("invalid role for native tool invocation")
                    ident = block.get("id")
                    args = block.get("input", {})
                    if not _identifier(ident) or not isinstance(args, dict) or not _identifier(block.get("name")):
                        raise ValueError("malformed native tool invocation")
                    if block["name"] == "Skill" and not _identifier(args.get("skill")):
                        raise ValueError("malformed Skill invocation")
                    key = (parent, ident)
                    if key in calls:
                        raise ValueError("duplicate Skill invocation ID")
                    call = {"id": ident, "tool": block["name"], "input": args,
                            "skill": args.get("skill") if block["name"] == "Skill" else None,
                            "outcome": "attempted"}
                    if parent is not None:
                        call["parent_tool_use_id"] = parent
                    calls[key] = call
                elif block.get("type") == "tool_result":
                    if record["type"] != "user" or message.get("role", "user") != "user":
                        raise ValueError("invalid role for native tool result")
                    failed = block.get("is_error", False)
                    if type(failed) is not bool:
                        raise ValueError("native tool result is_error must be boolean")
                    status = block.get("status", "failed" if failed else "completed")
                    if status not in ("running", "completed", "failed") or (
                            "status" in block and "is_error" in block):
                        raise ValueError("invalid native tool result status")
                    ident = block.get("tool_use_id")
                    if not _identifier(ident):
                        raise ValueError("malformed native tool result ID")
                    if ident in result_ids:
                        raise ValueError("duplicate tool result in one message")
                    result_ids.add(ident)
                    call = calls.get((parent, ident))
                    if call is not None:
                        if call["outcome"] != "attempted":
                            raise ValueError("duplicate Skill result")
                        if status != "running":
                            call["outcome"] = "failed" if status == "failed" else "succeeded"
    else:
        completed = any(record["type"] == "turn.completed" for record in records)
        errors = [record["type"] for record in records if record["type"] in ("error", "turn.failed")]
    loaded = {call["skill"] for (parent, _), call in calls.items()
              if parent is None and call["tool"] == "Skill" and call["outcome"] == "succeeded"}
    prohibited = sorted({call["skill"] for call in calls.values() if call["tool"] == "Skill"} & forbidden_names)
    missing = sorted(name for name, spellings in required_names.items() if not spellings & loaded)
    if prohibited:
        status = "refuted"
    elif client == "codex" or not (required or forbidden) or not completed or errors or missing:
        status = "unverified"
    else:
        status = "observed-loader-contract"
    return {"client": client, "status": status, "terminal_observed": completed,
            "calls": list(calls.values()),
            "adverse_calls": [call for call in calls.values() if call["outcome"] != "succeeded"],
            "missing_loader_success": missing,
            "prohibited_attempts": prohibited, "native_errors": errors,
            "trace_sha256": digest(text.encode("utf-8")),
            "limits": ["Declared prompt, model, effort and client version belong in the run record.",
                       "Explicit loading is not automatic selection; source reads may bypass Skill.",
                       "A loader event is not evidence of following the method or effective permissions.",
                       "Codex automatic discovery remains unverified by this event adapter.",
                       "Negative results cover only captured Skill-loader events, not all filesystem reads."]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=["claude", "codex"], required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--require", action="append", default=[])
    parser.add_argument("--forbid", action="append", default=[])
    parser.add_argument("--exact-skill-names", action="store_true",
                        help="match names literally, including unqualified names")
    args = parser.parse_args()
    try:
        intent, run = verify(args.receipt, args.manifest_sha256)
        result = inspect_events((args.receipt / "stdout.bin").read_text(encoding="utf-8"),
                                client=args.client, required=tuple(args.require), forbidden=tuple(args.forbid),
                                exact_skill_names=args.exact_skill_names)
        if (run["state"] != "completed" or run.get("changed_inputs")) and result["status"] != "refuted":
            result["status"] = "unverified"
        result["command"] = intent["argv"]
        result["source_inputs"] = intent["inputs_before"]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return {"observed-loader-contract": 0, "refuted": 1, "unverified": 2}[result["status"]]
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"native smoke: unverified: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
