"""Observe Codex shell results. An outer tool can still withhold or shorten them."""
from __future__ import annotations

from dataclasses import dataclass
import re

from route_evidence.core import loads

from . import receipts
from .patches import unresolved as _unresolved
from .predicates import MAX_COMMAND, SHELLS

_TIME = r"Wall time: [0-9]+(?:\.[0-9]+)? seconds\n"
_CODE = r"(-?[0-9]{1,10})\n"
_HEADER = re.compile(
    rf"(?:Exit code: {_CODE}{_TIME}|Chunk ID: [\w-]+\n{_TIME}Process exited with code {_CODE}"
    r"(?:Original token count: [0-9]+\n)?)(?:Final output|Output):\n"
)


@dataclass(frozen=True)
class Result:
    status: int | None
    output: str
    structured: bool


def finish(event, *, include_plain=False) -> Result | None:
    """Only a host object carries status separately. Even an entire string envelope can be printed."""
    if not isinstance(event, dict) or event.get("hook_event_name") != "PostToolUse" or _unresolved(event):
        return None
    tool, data = event.get("tool_name"), event.get("tool_input")
    if not isinstance(tool, str) or (tool not in SHELLS and tool != "exec_command"):
        return None
    if not isinstance(data, dict) or data.get("run_in_background"):
        return None
    command = data.get("cmd" if tool == "exec_command" else "command")
    if (not isinstance(command, str) or not command.strip()
            or any(data[key] != command for key in ("cmd", "command") if key in data)):
        return None
    response = event.get("tool_response")
    structured = isinstance(response, dict)
    if isinstance(response, str):
        response = response.replace("\r\n", "\n")
        if match := _HEADER.match(response):
            return Result(int(match[1] or match[2]), response[match.end():], False)
        if not response.lstrip().startswith("{"):
            # Some clients give the hook only stdout, including on failure. An
            # attempt and an exact text match can inform a hint, never a gate.
            if (include_plain and response.strip() and
                    not re.search(r"(?im)^\s*(?:Exit code:|Chunk ID:|Process running with session ID)", response)):
                return Result(None, response, False)
            return None
        try:
            response = loads(response)
        except ValueError:
            return None
        if not isinstance(response, dict) or "metadata" not in response or "output" not in response:
            return None
    if not isinstance(response, dict):
        return None
    parts = response, response.get("metadata", {})
    if any(not isinstance(part, dict) or _unresolved(part) or part.get("session_id") is not None
           for part in parts):
        return None
    codes = [part[key] for part in parts for key in ("exit_code", "exitCode") if key in part]
    if not codes or any(type(code) is not int or code != codes[0] for code in codes):
        return None
    output = response.get("stdout", response.get("output", ""))
    if not isinstance(output, str) or response.get("output", output) != output:
        return None
    return Result(codes[0], output, structured)


def material(command, result, wanted):
    """Full text observed at the tool, excluding an indicated failure. Never a delivery receipt."""
    if (result is None or result.status not in (0, None) or not result.output
            or not isinstance(command, str) or len(command) > MAX_COMMAND):
        return {}
    return {pair: receipts.revision(body) for pair in receipts.path_targets(command, wanted)
            if receipts.contains(result.output, body := receipts.source(*pair))}
