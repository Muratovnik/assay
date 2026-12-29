"""Correlate Codex tool events without reading transcripts or retaining their contents.

A shell result can be an inner result. Matching text only quiets a redundant
hint in this turn. It never certifies a read, grants authority or causes a denial.
"""
from __future__ import annotations

import hashlib
import json
import os

from . import branches, changed_tests, codex_web, midturn, patches, receipts, reports, reruns, shell_results
from .predicates import SHELLS, MAX_COMMAND, external, test_file
from .state import put_bounded

KIND = "codex-turn"
MAX_CALLS = 64
MAX_SCENARIOS = 24
MAX_INPUTS = 48
MAX_CREATED = 256
SHELL = SHELLS | {"exec_command"}
PRE, POST = "PreToolUse", "PostToolUse"


def _key(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def _token(value):
    return isinstance(value, str) and 0 < len(value) <= 256


def _wanted(rules, enabled):
    pairs = {(name, None) for name in enabled}
    pairs.update((row.skill, ref) for row in branches.BRANCHES
                 if row.rule in rules.branch_rules and row.skill in enabled for ref in row.references)
    if reruns.RULE in rules.rerun_rules and reruns.SKILL in enabled:
        pairs.add((reruns.SKILL, reruns.REFERENCE))
    return pairs


def _matched(record, name, ref=None):
    observed = record.get("material", {}).get(_key(name, ref))
    if not observed:
        return False
    current = receipts.source(name, ref)
    return bool(current and observed["revision"] == receipts.revision(current))


def _add(decision, text):
    decision["context"] = "\n\n".join(filter(None, (decision["context"], text)))


def _paths(change, cwd):
    # The patch lists changes, not the complete pre-existing file.
    path = os.path.normpath(os.path.join(cwd, change.path))
    if change.kind == "Add":
        return "Write", {"file_path": path, "content": change.new}
    old = change.old
    if change.context and (branches.MANIFEST.search(path) or test_file(path)):
        old += "\n" + change.context
    return "Edit", {"file_path": path, "old_string": old, "new_string": change.new}


def _guidance(record, candidates, rules, enabled):
    shown = record.get("shown", [])
    matches = {rule for tool, data in candidates for rule, _ in branches.signs(tool, data)}
    covered = set()
    notes, keys = [], []
    for row in branches.BRANCHES:
        if (row.rule not in matches or row.rule not in rules.branch_rules
                or row.skill not in enabled or row.rule in shown):
            continue
        missing = [ref for ref in row.references
                   if _key(row.rule, ref) not in shown and not _matched(record, row.skill, ref)]
        if missing:
            refs = ", ".join(f"{row.skill}/references/{ref}" for ref in missing)
            advice = row.advice or f"Check whether this involves {row.condition}."
            notes.append(f"Assay branch note: {advice} If needed, see {refs}.")
            keys.extend(_key(row.rule, ref) for ref in missing)
            covered.add(row.skill)
    # A specific note replaces only its own skill's generic reminder. Another
    # file in the patch can call for a different skill, in either order.
    general = {rule for tool, data in candidates for rule, _ in midturn.signs(tool, data)}
    for row in midturn.ROWS:
        if row.skill in covered:
            keys.append(row.rule)
        elif (row.rule in general and row.rule in rules.midturn_rules and row.skill in enabled
              and row.rule not in shown and not _matched(record, row.skill)):
            notes.append(f"Assay skill note: this call {row.action}. Check {row.decision} "
                         f"with {row.skill}/SKILL.md if needed.")
            keys.append(row.rule)
    return keys, notes


def _scenario(event, command, rules, enabled):
    if reruns.RULE not in rules.rerun_rules or reruns.SKILL not in enabled:
        return None
    # Use the same path rules for the command and its inputs, even on a different host OS.
    cwd = event["tool_input"].get("workdir", ".")
    if isinstance(cwd, str) and cwd:
        cwd = reruns._resolve(event["cwd"], cwd)
    return reruns.scenario(command, cwd, event["tool_name"])


def _run(record, scenario, result):
    paths, docs = scenario.inputs()
    if len(paths) > MAX_INPUTS:
        return
    runs = record.setdefault("runs", {})
    if scenario.key not in runs:
        if len(runs) >= MAX_SCENARIOS:
            del runs[next(iter(runs))]
        runs[scenario.key] = {"count": 0, "inputs": [_key(path) for path in paths],
                              "docs": _key(docs) if docs else None}
    runs[scenario.key]["count"] += 1
    if not result.structured:
        runs[scenario.key]["uncertain"] = True


def _changed(record, change, cwd):
    path = reruns._resolve(cwd, change.path)
    target = _key(path)
    folders = set()
    if path.endswith(".md"):
        folders = {_key(path[:i + 1]) for i, char in enumerate(path) if char == "/"}
    for key, run in list(record.get("runs", {}).items()):
        if target in run["inputs"] or run["docs"] in folders:
            del record["runs"][key]


def _patch_result(record, edits, event, rules, enabled, decision):
    created = record.setdefault("created", [])
    for change in edits:
        cwd = event["cwd"]
        _changed(record, change, cwd)
        tool, data = _paths(change, cwd)
        path = data["file_path"]
        name = os.path.normcase(path)
        key = _key(name)
        test = test_file(path)
        if test and change.kind == "Add" and key not in created:
            created.append(key)
            del created[:-MAX_CREATED]
        if (test and key not in created and (change.kind == "Delete" or change.loses_lines)
                and rules.test_change_note and changed_tests.SKILL in enabled and not record.get("notified")):
            _add(decision, changed_tests.text(os.path.basename(path)))
            record["notified"] = True
        if test or midturn.classify(path) in reports.CODE:
            if "report-verification" in rules.report_rules and "code-change" in enabled and not record.get("code"):
                record["code"] = True
                _add(decision, "Assay report check: before handoff, match each original requirement and caveat to "
                               "the version checked and the result the recipient can use. For finite jobs, confirm "
                               "completion, failure or explicit handoff. For services, check readiness. Preserve "
                               "requested formats. Where allowed, report actual outcomes in Status | Check | Result.")
        if (tool == "Write" and "plan-existing" in rules.report_rules and "implementation-planning" in enabled
                and not record.get("plan_note") and reports.missing_existing(path, change.new)):
            _add(decision, "Assay plan check: if this is an implementation plan, include what already exists, "
                           "where you checked and why the options fit or do not.")
            record["plan_note"] = True


def _review(record, event, decision):
    last = event.get("last_assistant_message")
    if (not record.get("code") or record.get("reviewed") or event.get("stop_hook_active") is not False
            or record.get("pending") or not isinstance(last, str) or not reports.incomplete_verification(last)):
        return
    record["reviewed"] = True
    decision["continuation"] = (
        "Assay report check: a code edit completed. Recheck the original request, the actual checks and remaining "
        "caveats against the version being handed off. If the requested format allows, complete the unfinished "
        "Status | Check | Result table using existing evidence. Keep failures and open checks explicit. "
        "Preserve exact formats. No new tools or actions are authorized.")


def _tool(record, event, rules, enabled, decision):
    name, tool, data = event["hook_event_name"], event.get("tool_name"), event.get("tool_input")
    ident = event.get("tool_use_id")
    if not _token(ident) or not isinstance(data, dict):
        return False
    web = tool == codex_web.TOOL
    if web and not codex_web.requested(data, rules):
        return False
    patch = tool == "apply_patch"
    command = data.get("cmd" if tool == "exec_command" else "command")
    scenario = None
    research = reading = moving = False
    if tool in SHELL:
        if not isinstance(command, str) or not command or len(command) > MAX_COMMAND:
            return False
        scenario = _scenario(event, command, rules, enabled)
        research = external(command)
        moving = bool(branches.MOVE.match(command.lstrip()))
        reading = "SKILL.md" in command or "/references/" in command.replace("\\", "/")
    elif not web and not (patch and isinstance(command, str) and command):
        return False
    if not (patch or web or scenario or research or reading or moving):
        return False
    key, digest = _key(ident), _key(tool, data)
    pending = record.setdefault("pending", {})
    ended = record.setdefault("ended", [])
    if key in ended:
        return False
    if name == PRE:
        if key in pending:
            if pending[key]["digest"] != digest:
                pending[key]["digest"] = None
            return True
        if len(pending) >= MAX_CALLS:
            del pending[next(iter(pending))]
        call = pending[key] = {"digest": digest}
        if scenario:
            run = record.get("runs", {}).get(scenario.key, {})
            if (run.get("count", 0) >= reruns.THRESHOLD - 1 and not run.get("warned")
                    and not _matched(record, reruns.SKILL, reruns.REFERENCE)):
                _add(decision, reruns.text(scenario.label, run["count"] + 1, uncertain=run.get("uncertain")))
                call["rerun"] = True
        if patch or research or moving:
            candidates = ([_paths(c, event["cwd"]) for c in patches.requested(data)
                           if c.kind != "Delete" or branches.QUALITY.search(os.path.join(event["cwd"], c.path))]
                          if patch else [("Bash", {"command": command})])
            hints, notes = _guidance(record, candidates, rules, enabled)
            if hints:
                call["hints"] = hints
                _add(decision, "\n\n".join(notes))
            if (research and rules.fetch_note and not record.get("source")
                    and digest not in record.get("source_attempts", [])):
                _add(decision, "Assay source check: distinguish the actual retrieved passage from a search result, "
                               "summary or partial output. Limit claims to the evidence available.")
                call["source"] = True
        return True
    if key in pending and pending[key]["digest"] == digest and patches.in_progress(event):
        return False
    call = pending.pop(key, None)
    ended.append(key)
    del ended[:-MAX_CALLS * 2]
    if not call or call["digest"] != digest:
        return True
    attempts = record.get("source_attempts", [])
    repeated = digest in attempts
    if repeated:
        attempts.remove(digest)
    if patches.failed(event, envelope=True):
        return True
    if web:
        note = codex_web.feedback(record, data, event.get("tool_response"), rules)
        if note:
            _add(decision, note)
        return True
    if patch:
        changes = patches.changes(data, event.get("tool_response"))
        if not changes:
            return True
        _patch_result(record, changes, event, rules, enabled, decision)
    else:
        result = shell_results.finish(event, include_plain=True)
        if not result:
            return True
        if scenario:
            _run(record, scenario, result)
            if call.get("rerun") and scenario.key in record.get("runs", {}):
                record["runs"][scenario.key]["warned"] = True
        if result.status or (moving and result.status is None):
            return True
        if reading:
            for pair, revision in shell_results.material(command, result, _wanted(rules, enabled)).items():
                record.setdefault("material", {})[_key(*pair)] = {
                    "revision": revision, "structured": result.structured}
        if call.get("source") or repeated:
            if result.structured:
                record["source"] = True
            else:
                record["source_attempts"] = [*attempts, digest][-MAX_CALLS:]
    hints = call.get("hints") or ([call["hint"]] if call.get("hint") else [])
    if hints:
        shown = record.setdefault("shown", [])
        specific = {row.skill for row in branches.BRANCHES if row.rule in hints}
        for rule in [*hints, *(row.rule for row in midturn.ROWS if row.skill in specific)]:
            if rule not in shown:
                shown.append(rule)
    return True


def observe(tx, actor, now, event, rules, fingerprint, decision, *, review, duplicate=False):
    """Keep test provenance and bounded replay protection apart from turn-local material."""
    name = event["hook_event_name"]
    if name == "SessionEnd" or (name == "SessionStart" and event.get("source") in {"startup", "clear", "fork"}):
        tx.delete(KIND, actor)
        return
    record = tx.get(KIND, actor) or {}
    keep = {key: record[key] for key in ("created", "notified", "retired") if key in record}
    reset = name in {"PostCompact", "SessionStart"}
    if reset or (record and record.get("revision") != fingerprint):
        if record:
            restored = {**keep, "revision": fingerprint}
            if "turn" in record:
                # Invalidate the content of both finished and in-flight calls.
                # A replay after compaction is still the old call.
                restored["turn"] = record["turn"]
                if record.get("prompted"):
                    restored["prompted"] = True
                restored["ended"] = [*record.get("ended", []), *record.get("pending", {})][-MAX_CALLS * 2:]
            record = restored
            put_bounded(tx, KIND, actor, record, now)
        if reset:
            return
    if name not in {PRE, POST, "Stop", "SubagentStop", "UserPromptSubmit"} or not _token(event.get("turn_id")):
        return
    turn = _key(event["turn_id"])
    if duplicate:
        # A previous hint suppresses output, not the check for two inputs under one ID.
        if turn == record.get("turn") and name == PRE:
            pending = record.get("pending", {}).get(_key(event.get("tool_use_id")))
            if pending and pending["digest"] != _key(event.get("tool_name"), event.get("tool_input")):
                pending["digest"] = None
                put_bounded(tx, KIND, actor, record, now)
        return
    if record.get("turn") != turn:
        if turn in keep.get("retired", []):
            return
        if name == PRE and record.get("prompted"):
            return
        if name not in {PRE, "UserPromptSubmit"} and not (name == POST and "turn" not in record):
            return
        if "turn" in record:
            keep["retired"] = [*keep.get("retired", [])[-63:], record["turn"]]
        record = {**keep, "turn": turn, "revision": fingerprint}
    if name == "UserPromptSubmit":
        record["prompted"] = True
    elif name in {"Stop", "SubagentStop"}:
        if review and "report-verification" in rules.report_rules:
            _review(record, event, decision)
        if not decision.get("continuation"):
            if not record.get("prompted"):
                return
            del record["prompted"]
    elif not _tool(
            record, event, rules, {row["skill"].split("/", 1)[1] for row in rules}, decision):
        return
    # Remember even a prompt without a tool so its late calls cannot retire a newer request.
    put_bounded(tx, KIND, actor, record, now)
