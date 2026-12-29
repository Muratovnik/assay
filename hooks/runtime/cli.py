#!/usr/bin/env python3
"""One plugin entry per event; only the routing owner can reject an operation."""
from __future__ import annotations

import json
import os
import sys

# -I ignores cwd/PYTHONPATH. Import only installed, task-owned modules.
_PLUGIN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
sys.path.insert(0, os.path.join(_PLUGIN, "hooks"))
sys.path.insert(0, os.path.join(_PLUGIN, "skills", "route-subagents", "scripts"))
from runtime import gate

# Most Claude tool calls are ones no check answers or records. Their reply is printed here,
# before the rules, routing modules and stores below are loaded; any other run reads on.
_STDIN = gate.read(sys.argv[1:]) if __name__ == "__main__" else None
if _STDIN is not None and gate.quiet(_STDIN):
    print(json.dumps({}))
    raise SystemExit(0)

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
from runtime.activation import evaluate, load_rules
from runtime.events import recognized
from runtime.predicates import reading_profile
from runtime import (state, routing_binding, skill_gate, sources, branches, midturn, reruns, reports, handback,
                     changed_tests, claude_context)
from route_evidence.client_capabilities import contract, codex_route_check
from route_evidence.core import ConfigurationProblem, loads
from route_evidence import route_table
from route_evidence.pipeline_config import tool_agent
# host_observations loads where a launch needs it: every tool call starts this process.
# No hook path imports route_evidence.service (asyncio, HTTP, process control): the
# launch check, which refuses on timeout, loads its configuration from pipeline_config.
from routing_hook import explicit_launch, deny
from skill_reminder import reminder

MAX_INPUT = gate.MAX_INPUT
# The refusal carries the rule, because an open session may hold an older skill.
NESTED_SPAWN = ("only the primary agent launches agents, so delegation stays one level deep. "
                "Do this part of the work yourself; if a step needs a separate agent, finish your packet and "
                "name that step in your report so the primary can route and launch it.")


# Options of the removed feedback recorder. A configuration that still names one is
# refused with the list, not with the generic unknown-option error.
REMOVED_OPTIONS = frozenset({"record_events", "feedback_capture", "feedback_trigger"})


class RemovedOptions(ValueError):
    """The hook configuration names an option that no longer exists; the message says which."""


def read_json(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("oversized configuration")
    value = loads(raw.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("configuration must be an object")
    return value


def options(environment):
    location = environment.get("ASSAY_HOOK_CONFIG")
    if location and (not isinstance(location, str) or not Path(location).is_absolute()):
        raise ValueError("hook configuration path must be absolute")
    raw = read_json(location) if location else {}
    removed = sorted(set(raw) & REMOVED_OPTIONS)
    if removed:
        raise RemovedOptions("Assay: hook options " + ", ".join(removed) + " were removed together with "
                             "feedback capture and event recording; delete them from the hook configuration.")
    if set(raw) - {"disabled_rules", "disabled_skills", "state_dir", "skill_note_form", "ui_edit_review",
                   "codex_report_review"}:
        raise ValueError("unknown hook option")
    value = {"disabled_rules": [], "disabled_skills": [], "skill_note_form": "note", "ui_edit_review": False,
             "codex_report_review": False,
             "state_dir": environment.get("PLUGIN_DATA") or environment.get("CLAUDE_PLUGIN_DATA"), **raw}
    for key in ("disabled_rules", "disabled_skills"):
        if not isinstance(value[key], list) or any(not isinstance(v, str) for v in value[key]):
            raise ValueError("invalid disabled rules or skills")
    if not isinstance(value["ui_edit_review"], bool):
        raise ValueError("ui_edit_review must be a boolean")
    if not isinstance(value["codex_report_review"], bool):
        raise ValueError("codex_report_review must be a boolean")
    if not isinstance(value["skill_note_form"], str) or value["skill_note_form"] not in midturn.FORMS:
        raise ValueError("invalid skill note form")
    if value["state_dir"] is not None and (not isinstance(value["state_dir"], str) or not Path(value["state_dir"]).is_absolute()):
        raise ValueError("hook state directory must be absolute")
    return value


def routing_config(environment):
    """The routing configuration the launch check applies, or None without one.

    `ASSAY_ROUTING_CONFIG` names it directly; otherwise the plugin's routing
    binding does, so an owner who set up the binding gets the check without
    another setting.
    """
    from route_evidence.pipeline_config import load_config
    location = environment.get("ASSAY_ROUTING_CONFIG")
    if location:
        return load_config(Path(location))
    binding = routing_binding.configuration(environment)
    return load_config(Path(binding["config"])) if binding else None


# Shown at session start when loading the routing configuration failed inside Assay. What the
# owner must change in the configuration or its file carries its own message.
ROUTING_UNUSABLE = "it could not be validated because of an internal error; launches stay refused until it loads."


def session_routing(event, client, environment):
    """What the session reminder needs to know about routing, resolved like the launch check.

    The checklist describes the route table, so a loaded configuration counts
    only with a table for this client; without one the launch check is the
    evidence-only check, or none, and speaks at the launch. A configuration named
    by the variable or bound in the plugin data that cannot be loaded counts
    anyway: its launches are refused, so the checklist is the right guidance and
    the reason is added to it. Nothing here raises; session start never fails
    over routing.
    """
    if event.get("hook_event_name") != "SessionStart":
        return {}
    try:
        config = routing_config(environment)
        return {"routing": config is not None and config.get("routes") is not None
                and config.get("client") == client}
    except ConfigurationProblem as exc:
        return {"routing": True, "problem": str(exc)}
    except Exception:
        return {"routing": True, "problem": ROUTING_UNUSABLE}


def explicit_routes(event, client, environment):
    """The launch check of a configured routing configuration.

    With a route table every spawn must follow its declared class, and a spawn
    the table does not check is pointed at it instead of the generic launch
    reminder; without one a Claude spawn must still name both settings. A
    Claude spawn from inside a subagent is refused before either check: only
    the primary routes. Codex does not guarantee caller identity for every
    launch, so its depth is left to the instructions. `agents.max_depth` did not hold on
    codex-cli 0.171.0. A tool agent such as web-fetch, which
    stands in for a tool, gets neither check nor note. A missing, unreadable or retired
    configuration refuses a recognized launch; no configuration keeps ordinary
    delegation.
    """
    spec = route_table.SPAWN.get(client)
    if (spec is None or event.get("hook_event_name") != "PreToolUse"
            or event.get("tool_name") not in spec["tools"]):
        return {}
    try:
        config = routing_config(environment)
        if config is None:
            return {}
        if client == "claude" and event.get("agent_id") is not None and config.get("client") == client:
            return deny(NESTED_SPAWN)
        if client == "claude" and tool_agent(event.get("tool_input")):
            return {}  # A tool agent stands in for a tool: no class to check and no routing to point at.
        table = config.get("routes")
        if table is None:
            return explicit_launch(event, config) if client == "claude" else {}
        mode = config["pipeline"]
        if config.get("client") != client:
            return {}
        # The table, not the generic launch reminder, describes routing here.
        outside = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": route_table.OUTSIDE}}
        if mode["explicit_routes"] != "require":
            return outside
        reason = route_table.check_launch(client, event.get("tool_name"), event.get("tool_input"), table,
                                          unrouted=mode["unrouted_agents"], environment=environment,
                                          cwd=event.get("cwd"))
        if reason:
            return deny(reason)
        note = route_table.admission(client, event.get("tool_name"), event.get("tool_input"), table,
                                     unrouted=mode["unrouted_agents"])
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": note}} if note else outside
    except ConfigurationProblem as exc:
        # The message names keys and file names only, never paths or payloads.
        return deny(str(exc))
    except Exception:
        return deny("routing configuration could not be validated; restore the configured route table before delegation")


READ_TOOLS = frozenset({"Read", "Grep", "Glob", "read_file", "list_dir", "find_file", "view_image",
                        "search_for_pattern", "get_symbols_overview", "find_symbol", "find_referencing_symbols",
                        "read_mcp_resource", "list_mcp_resources", "list_mcp_resource_templates",
                        "search_openai_docs", "fetch_openai_doc"})
# The host channel that delivers a subagent's final report to the primary. A
# reading role exists to return findings; denying it silences the review.
REPORT_TOOLS = frozenset({"SubagentHandback"})
# Tools a profile's own projection grants beyond workspace reading.
PROFILE_TOOLS = {"official-docs-researcher": frozenset({"WebFetch", "WebSearch", "ToolSearch"})}


def reading_role(role):
    return reading_profile(role) is not None


def reviewer_boundary(event, client, environment, *, clock=None):
    """The refusal a reading role gets for a tool outside its profile, or {}.

    When Codex omits the role, check the SubagentStart record under the
    agent or transcript id within this client and workspace. A Claude tool call
    of a subagent carries agent_id; one without it comes from the session itself,
    which no SubagentStart records, so the lookup is skipped there.
    """
    role = event.get("agent_type")
    reading = reading_role(role)
    if isinstance(role, str) and not reading:
        return {}
    if event.get("hook_event_name") not in {"SubagentStart", "PreToolUse"}:
        return {}
    session, agent = event.get("session_id"), event.get("agent_id")
    directory = environment.get("PLUGIN_DATA") or environment.get("CLAUDE_PLUGIN_DATA")
    top_level = client == "claude" and event["hook_event_name"] == "PreToolUse" and not agent
    if (directory and isinstance(session, str) and session and not top_level
            and (not reading or event["hook_event_name"] == "SubagentStart")):
        from route_evidence.core import digest
        from route_evidence.pipeline_store import PipelineStore
        import re
        import time
        now = clock() if clock else time.time()
        observed_agent = agent
        if not observed_agent and isinstance(event.get("transcript_path"), str):
            match = re.search(r"([0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})\.jsonl$", event["transcript_path"])
            observed_agent = match[1] if match else None
        if isinstance(observed_agent, str) and observed_agent:
            key = digest({"client": client, "cwd": event.get("cwd"), "session": session, "agent": observed_agent})
            boundary_root = Path(directory) / "profile-boundaries"
            if event["hook_event_name"] == "PreToolUse" and not boundary_root.exists():
                return {}
            with PipelineStore(boundary_root, clock=clock or time.time).transaction() as tx:
                if event.get("hook_event_name") == "SubagentStart" and isinstance(role, str):
                    tx.put("profile", key, {"role": role}, now + 86400)
                elif not role:
                    record = tx.get("profile", key)
                    role = record["role"] if record else None
    profile = reading_profile(role)
    if event.get("hook_event_name") != "PreToolUse" or profile is None:
        return {}
    tool = event.get("tool_name", "")
    if (tool in READ_TOOLS | REPORT_TOOLS | PROFILE_TOOLS.get(profile, frozenset())
            or (tool.startswith(("mcp__serena__", "mcp__openaiDeveloperDocs__"))
                and tool.rsplit("__", 1)[-1] in READ_TOOLS)):
        return {}
    return deny("This profile is a reading role: return findings and receipts to the primary; "
                "task/checklist, memory, file writes, shell execution and further delegation are unavailable")


STOPS = frozenset({"Stop", "SubagentStop"})


def _shown(feedback, check):
    """The feedback with the line Claude Code shows the person, who otherwise sees only the short reply it leads to."""
    return {**feedback, "systemMessage": f"Assay: {check} sent Claude a note."} if feedback else {}


def stop_feedback(event, rules, enabled, settings, kwargs, *, hand_back=False):
    """The one continuation a Claude stop gets, or {}.

    The skill gate goes first, then a contradicted read claim, then the branch
    note, which the report check joins, since a turn continues at most once. The
    hand-back hold passes a stop event built from the report and refuses with
    the same text, without the line. The same stored key allows a retry.
    """
    gate = {}
    if rules.skill_gate and settings["state_dir"]:
        gate = skill_gate.apply(event, enabled, settings["state_dir"], **kwargs)
        if gate and not hand_back:
            return _shown(gate, "skill gate")
    note, check = (sources.stopped(event) if rules.read_claims else {}), "source check"
    if not note and rules.branch_rules:
        note, check = branches.stopped(event, rules.branch_rules, enabled), "branch check"
    lines = reports.stopped(event, rules.report_rules, enabled) if rules.report_rules else {}
    if hand_back and not lines and (not note or check == "branch check"):
        # A delivery gap alone can prompt a check but cannot withhold the worker's report.
        advisory = gate or note
        if advisory:
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                    "additionalContext": advisory["hookSpecificOutput"]["additionalContext"]}}
    if lines and note:
        note["hookSpecificOutput"]["additionalContext"] += "\n\n" + lines["hookSpecificOutput"]["additionalContext"]
        check += " and report check"
    return _shown(note, check) or _shown(lines, "report check")


def _joined(note, refusal):
    """One reply for a call that a note or refusal and the question refusal both answer.

    Two refusals in a row would cost the owner's question a third call, so the
    refusal carries the other text before its own; each check has kept its key, so
    the retry passes both.
    """
    if not refusal or not note:
        return note or refusal
    output = note["hookSpecificOutput"]
    first = output.get("permissionDecisionReason") or output.get("additionalContext", "")
    reason = refusal["hookSpecificOutput"]["permissionDecisionReason"]
    return {"hookSpecificOutput": {**refusal["hookSpecificOutput"], "permissionDecisionReason": first + "\n\n" + reason}}


def _stop_note(event, rules, enabled, settings, kwargs, legacy):
    """The continuation of a Claude turn or worker that stops, or {}."""
    # Avoid checking a successful hand-back twice across client versions.
    # A worker waiting on a command still owes its final report.
    if handback.handed_back(event) or reports.waiting(event):
        return {}
    return stop_feedback(event, rules, enabled, settings, kwargs)


def _tool_call_note(event, rules, enabled, settings, kwargs, legacy):
    """The note or refusal of a Claude tool call, or {}.

    The launch reminder owns its call: beside it the skill note, the rerun note and the
    question refusal stay silent. The hand-back hold does not depend on it.
    """
    state_dir = settings["state_dir"]
    if rules.handback_hold and handback.handing_back(event):
        # The stop checks run before the report is delivered, while a refusal can still change it;
        # a retry or a session without a place for the key cannot be refused, so it skips them.
        note = {}
        if handback.pending(event, state_dir, **kwargs):
            feedback = stop_feedback(handback.stop_event(event), rules, enabled, settings, kwargs, hand_back=True)
            note = (feedback if feedback.get("hookSpecificOutput", {}).get("hookEventName") == "PreToolUse"
                    else handback.held(event, feedback, state_dir, **kwargs))
    else:
        note = {}
        # A specific reference is more useful than a second, generic skill note.
        if rules.branch_rules and not legacy and settings["skill_note_form"] == "note":
            note = branches.checked(event, rules.branch_rules, enabled, state_dir, **kwargs)
        if rules.midturn_rules and not legacy and not note:
            note = midturn.checked(event, rules.midturn_rules, enabled, state_dir,
                                   form=settings["skill_note_form"], **kwargs)
    # A rerun of one scenario while its reference is unread; a skill note on the same call goes first.
    if not note and rules.rerun_rules and not legacy:
        note = reruns.checked(event, rules.rerun_rules, enabled, state_dir, **kwargs)
    # A question to the owner, refused once so its numbers and claims rest on sources checked for it.
    if rules.question_sources and not legacy:
        note = _joined(note, sources.asked(event, state_dir, **kwargs))
    return note


def _tool_result_note(event, rules, enabled, settings, kwargs, legacy):
    """Notes for a completed Claude tool call."""
    state_dir = settings["state_dir"]
    # A fetch can show a summary and a cut page at once; one context carries both notes.
    parts = [part["hookSpecificOutput"]["additionalContext"] for part in (
        sources.fetched(event, state_dir, **kwargs) if rules.fetch_note else {},
        sources.cut(event, state_dir, **kwargs) if rules.truncation_note else {},
        sources.searched(event, state_dir, **kwargs) if rules.search_note else {}) if part]
    return ({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n\n".join(parts)}}
            if parts else {})


# The checks of each Claude event that can answer it with a note or a refusal; an event absent here has
# none. Each takes the event, the rules, the enabled skills, the settings, the clock arguments and
# `legacy`, the session or launch reminder already chosen for the event.
CLAUDE_NOTES = {**dict.fromkeys(STOPS, _stop_note), "PreToolUse": _tool_call_note, "PostToolUse": _tool_result_note}


def _process(event, client, environment, *, root=ROOT, clock=None):
    if not recognized(event, client):
        return {}, None
    try:
        protected = reviewer_boundary(event, client, environment, clock=clock) or explicit_routes(event, client, environment)
    except Exception:
        if event.get("hook_event_name") == "PreToolUse":
            return deny("read-only profile identity could not be checked; repair the profile hook state before retrying"), None
        return {}, "Assay: profile identity capture unavailable; reviewer enforcement is unverified."
    denied = protected.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"
    outcome = "deny" if denied else "guard" if protected else None
    legacy = {}
    notice = {}
    try:
        # Basic reminders do not depend on prompt rules, the parser or state.
        # Keep them as a fallback; a routing reply always remains authoritative.
        # A tool agent such as web-fetch stands in for a tool, so the launch reminder is not for it.
        if (not protected and event["hook_event_name"] in {"SessionStart", "PreToolUse"}
                and not (client == "claude" and tool_agent(event.get("tool_input")))):
            legacy = reminder(event, environment, client=client, **session_routing(event, client, environment))
        settings = options(environment)
        rules, fingerprint = load_rules(root, disabled_rules=settings["disabled_rules"], disabled_skills=settings["disabled_skills"])
        loaded = []
        name = event["hook_event_name"]
        enabled = {rule["skill"].split("/", 1)[1] for rule in rules}
        kwargs = {"clock": clock} if clock else {}
        if client == "claude" and name in {"PreToolUse", "Stop", "SubagentStop", "UserPromptSubmit"}:
            event = claude_context.bind(event, settings["state_dir"], **kwargs)
        if client == "claude" and name == "UserPromptSubmit" and rules.skill_gate and settings["state_dir"]:
            loaded = skill_gate.loaded(event, enabled, settings["state_dir"], **kwargs)
        # A routing reply is the one voice of its event.
        check = CLAUDE_NOTES.get(name) if client == "claude" and not protected else None
        note = check(event, rules, enabled, settings, kwargs, legacy) if check else {}
        if client == "codex" and name == "PreToolUse" and rules.question_sources and not (protected or legacy):
            note = sources.asked(event, settings["state_dir"], client=client, **kwargs)
        if rules.ui_review and "ui-delivery" in enabled and not (protected or legacy or note):
            if name == "PreToolUse":
                note = sources.browser_review(event, settings["state_dir"], client=client, **kwargs)
            elif settings["ui_edit_review"] and name in {"PostToolUse", "Stop"}:
                note = sources.ui_change(event, settings["state_dir"], client=client, **kwargs)
        if (client == "claude" and rules.test_change_note and not (protected or legacy)
                and note.get("hookSpecificOutput", {}).get("permissionDecision") != "deny"):
            edit = changed_tests.checked(event, enabled, settings["state_dir"], **kwargs)
            if edit and note:
                note["hookSpecificOutput"]["additionalContext"] += "\n\n" + edit["hookSpecificOutput"]["additionalContext"]
            else:
                note = note or edit
        if note and (client != "codex" or note.get("hookSpecificOutput", {}).get("permissionDecision")):
            return note, None
        if "systemMessage" in note:
            # A UI warning owns the Stop reply. Still retire this turn before
            # the next tool, even if the client omits the next prompt.
            notice, note = note, {}
        decision = ({"rule_ids": [], "context": ""} if protected
                    else evaluate(event, rules, client=client, loaded=loaded))
        if legacy:
            decision["context"] = legacy["hookSpecificOutput"]["additionalContext"]
        elif note:
            decision["context"] = note["hookSpecificOutput"]["additionalContext"]
        if settings["state_dir"]:
            kwargs = {"clock": clock} if clock else {}
            decision = state.apply(event, client, decision, rules, fingerprint, settings["state_dir"],
                                   outcome=outcome, loaded=loaded,
                                   review=settings["codex_report_review"] and not notice, **kwargs)
        if protected or notice:
            return protected or notice, None  # One voice; no competing permission/argument writers.
        if decision.get("continuation"):
            return {"decision": "block", "reason": decision["continuation"]}, None
        if decision["context"]:
            return {"hookSpecificOutput": {"hookEventName": event["hook_event_name"],
                                          "additionalContext": decision["context"]}}, None
        return {}, None
    except RemovedOptions as exc:
        return protected or legacy or notice, str(exc)
    except Exception:
        return protected or legacy or notice, "Assay: optional hints unavailable; routing decision and basic reminders retained. Run hooks doctor."


OBSERVED_EVENTS = frozenset({"PreToolUse", "PostToolUse", "PostToolUseFailure", "SubagentStop"})


def observe(event, client, environment, *, clock=None):
    """Record what a Claude launch's alias and effort ran as, in the binding's cache directory."""
    name = event.get("hook_event_name")
    if (client != "claude" or name not in OBSERVED_EVENTS
            or (name != "SubagentStop" and event.get("tool_name") not in route_table.SPAWN["claude"]["tools"])):
        return
    binding = routing_binding.configuration(environment)
    if binding is not None:
        from route_evidence import host_observations
        host_observations.observe(event, binding["cache_dir"], **({"clock": clock} if clock else {}))


def process(event, client, environment, *, root=ROOT, clock=None):
    result, error = _process(event, client, environment, root=root, clock=clock)
    if result.get("hookSpecificOutput", {}).get("permissionDecision") == "deny":
        return result, error
    try:
        observe(event, client, environment, clock=clock)
    except ConfigurationProblem as exc:
        error = "\n".join(part for part in (error, "Assay: " + str(exc)) if part)
    except Exception:
        diagnostic = "Assay: host observations unavailable; hook decision retained. Check the routing binding."
        error = "\n".join(part for part in (error, diagnostic) if part)
    if environment.get("ASSAY_REVIEW_EVENTS") == "1":
        try:
            from runtime import review_events
            review_events.observe(event, client, options(environment)["state_dir"],
                                  **({"clock": clock} if clock else {}))
        except Exception:
            error = "\n".join(part for part in (error, "Assay: review observations unavailable.") if part)
    return result, error


def doctor(client, environment, *, root=ROOT, settings_path=None):
    import importlib.util
    settings = options(environment)
    rules, fingerprint = load_rules(root, disabled_rules=settings["disabled_rules"], disabled_skills=settings["disabled_skills"])
    binding = routing_binding.configuration(environment)
    config = routing_config(environment) or {}
    result = {"capabilities": contract(client, config.get("pipeline", {}).get("host")),
              "rules": [r["id"] for r in rules], "rules_fingerprint": fingerprint,
              "skill_check": rules.skill_check,
              "skill_note_form": settings["skill_note_form"],
              "prompt_parser_available": importlib.util.find_spec("markdown_it") is not None,
              "state_configured": settings["state_dir"] is not None,
              "hooks_trusted": "unknown",
              "native_execution": "unverified", "model_compliance": "unverified",
              "routing_binding_found": binding is not None,
              "routing_config_found": bool(config),
              "settings_modified": False, "conflicts": []}
    if settings_path:
        supplied = read_json(settings_path).get("hooks", {})
        if not isinstance(supplied, dict):
            raise ValueError("invalid client hooks")
        # We can identify overlapping candidate handlers, not inspect arbitrary
        # scripts or prove that a dynamic command rewrites input.
        for group in supplied.get("PreToolUse", []):
            if not isinstance(group, dict):
                raise ValueError("invalid hook group")
            for hook in group.get("hooks", []):
                if isinstance(hook, dict) and hook.get("command"):
                    result["conflicts"].append({"kind": "external_pretool_handler_requires_review",
                                                "matcher": group.get("matcher", "*")})
        result["conflicts"] = result["conflicts"][:32]
    return result


def command_parser():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=("event", "doctor", "replay", "route-preflight",
                                                       "review-status"), default="event")
    parser.add_argument("--client", choices=("claude", "codex"), required=True)
    parser.add_argument("--input", type=Path, help="JSONL events for replay or JSON inputs for a read-only check")
    parser.add_argument("--settings", type=Path, help="read-only check of an explicitly supplied client settings file")
    return parser


# The command lines the client manifests run, read without argparse: building its parser loads
# its help formatter, shutil and locale on every event. Any other command line goes to the parser.
EVENT_RUNS = {(*prefix, "--client", client): client for prefix in ((), ("event",)) for client in ("claude", "codex")}


def arguments(argv):
    """(parser or None, parsed arguments) for a command line; an event run gets no parser."""
    argv = sys.argv[1:] if argv is None else argv
    client = EVENT_RUNS.get(tuple(argv))
    if client:
        from types import SimpleNamespace
        return None, SimpleNamespace(command="event", client=client, input=None, settings=None)
    built = command_parser()
    return built, built.parse_args(argv)


def main(argv=None, *, stdin=None):
    """Run one command; `stdin` is the event input the entry already read, read here when None."""
    parser, args = arguments(argv)
    try:
        if args.command == "doctor":
            print(json.dumps(doctor(args.client, os.environ, settings_path=args.settings)))
            return 0
        if args.command == "review-status":
            if not args.input:
                parser.error("review-status requires --input")
            try:
                from runtime.review_status import inspect_plans
                directory = options(os.environ)["state_dir"] if os.environ.get("ASSAY_REVIEW_EVENTS") == "1" else None
                report = inspect_plans(read_json(args.input), args.client, directory)
            except Exception:
                report = {"status": "unknown", "reason": "receiver inputs or review check unavailable"}
            print(json.dumps(report))
            return 0 if report["status"] in ("observed", "not_applicable") else 2
        if args.command == "route-preflight":
            if args.client != "codex" or not args.input:
                parser.error("route-preflight requires --client codex and --input")
            raw = read_json(args.input)
            report = codex_route_check(**raw)
            print(json.dumps(report))
            # This checks supplied configuration, not native launch/compliance.
            return 1 if report["conflicts"] else 2 if report["unverified"] else 0
        if args.command == "replay":
            if not args.input:
                parser.error("replay requires --input")
            # Offline replay never consumes real receipts or mutates installed
            # runtime state, even when a developer has those env vars set.
            with args.input.open("rb") as stream:
                index, failed = 0, False
                while raw := stream.readline(MAX_INPUT + 1):
                    if index >= 1000 or len(raw) > MAX_INPUT:
                        raise ValueError("replay bound exceeded")
                    event = loads(raw.decode("utf-8"))
                    if not recognized(event, args.client):
                        raise ValueError("unsupported replay event")
                    result, error = process(event, args.client, {})
                    failed = failed or error is not None
                    print(json.dumps({"index": index, "result": result, "error": error,
                                      "evidence": "synthetic_replay"}))
                    index += 1
            return 2 if index == 0 or failed else 0
        raw = stdin if stdin is not None else sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise ValueError("oversized event")
        event = loads(raw.decode("utf-8"))
        result, error = process(event, args.client, os.environ)
        print(json.dumps(result))
        if error:
            print(error, file=sys.stderr)
        return 0
    except RemovedOptions as exc:
        print(str(exc), file=sys.stderr)
        return 1 if args.command == "event" else 2
    except ConfigurationProblem as exc:
        print("Assay: " + str(exc), file=sys.stderr)
        return 1 if args.command == "event" else 2
    except Exception:
        print("Assay: invalid or unavailable hook input/configuration; no payload was recorded.", file=sys.stderr)
        # Event type is unknown. A missing/disabled/broken hook is not an
        # enforcement boundary; never claim a protected action was prevented.
        return 1 if args.command == "event" else 2


if __name__ == "__main__":
    raise SystemExit(main(stdin=_STDIN))
