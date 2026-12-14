"""Static cues from native results only. Never read project files or execute tool input."""
from __future__ import annotations

import re

from route_evidence.core import loads

MARKER = "ASSAY_UI_REVIEW "
FIELDS = {"build", "scenario", "state", "data", "mode", "status"}
UI_FILE = re.compile(r"\.(?:[cm]?[jt]sx?|vue|svelte|astro|html?|xaml|xml|dart|swift|qml)$", re.I)
STYLE = re.compile(r"\.(?:css|less|sass|scss)$", re.I)
CONTROL = re.compile(r"(?<![\w$])<(?:[\w.-]*?(?:button|dialog|modal|input|label|select|link|icon|form)|a)\b"
                     r"|\b(?:aria-label|accessibilityLabel)\s*[:=]"
                     r"|<[\w.-]+\s+[^<>]{0,512}\b(?:onClick|className|placeholder)\s*=", re.I)
NATIVE = re.compile(r"(?<![\w.])(?:Button|Text)\s*\(")
CLOSE = re.compile(r"\b(?:close|dismiss|CloseButton|DialogClose|закрыть)\b|[×✕✖]", re.I)
DIALOG = re.compile(r"\b(?:[\w.-]{0,64}(?:dialog|modal|sheet|drawer)|showModal)\b", re.I)
HEADER = re.compile(r"\*\*\* (Add|Update) File: (.+)")
SUCCESS = "Success. Updated the following files:"
CODEX_OUTPUT = re.compile(r"\A(?:Exit code: 0\nWall time: [\d.]+ seconds\n"
                          r"|Chunk ID: [\w-]+\nWall time: [\d.]+ seconds\nProcess exited with code 0\n"
                          r"(?:Original token count: \d+\n)?)(?:Final output|Output):\n")


def _signal(path, old, new, context):
    if old == new or not path or len(path) > 4096:
        return None
    changed = old + "\n" + new
    if STYLE.search(path):
        return "shared" if re.search(r"[{}:]|--", changed) else None
    if not UI_FILE.search(path):
        return None
    if re.search(r"\b(?:theme|tokens|palette)\b", path, re.I) and re.search(r"[:=]", changed):
        return "shared"
    def control(text):
        return CONTROL.search(text) or (path.lower().endswith((".swift", ".dart")) and NATIVE.search(text))

    if not control(changed) and not (changed.strip() and control(context)):
        return None
    if (DIALOG.search(context) and CLOSE.search(context) and CLOSE.search(new)
            and not CLOSE.search(old) and control(new)):
        return "exits"
    if (DIALOG.search(new) and CLOSE.search(old) and len(CLOSE.findall(new)) > len(CLOSE.findall(old))
            and len(CONTROL.findall(new)) > len(CONTROL.findall(old))):
        return "exits"
    return "surface"


def _patch(command, response):
    if not isinstance(command, str) or not isinstance(response, str):
        return set()
    lines, result = command.splitlines(), CODEX_OUTPUT.sub("", response, count=1).splitlines()
    if (not lines or lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch"
            or not result or result[0] != SUCCESS):
        return set()
    confirmed = set(result[1:])
    signals = set()
    path = None
    old, new, context = [], [], []
    for line in lines[1:]:
        if line.startswith("*** "):
            if path:
                signals.add(_signal(path, "\n".join(old), "\n".join(new), "\n".join(context)))
            old, new, context = [], [], []
            header = HEADER.fullmatch(line)
            path = None
            if header:
                status = "A " if header[1] == "Add" else "M "
                if status + header[2] in confirmed:
                    path = header[2]
        elif path:
            if line.startswith("+"):
                new.append(line[1:])
            elif line.startswith("-"):
                old.append(line[1:])
            elif line.startswith(" "):
                context.append(line[1:])
    return signals - {None}


def _failed(response):
    return (any(response.get(k) for k in ("error", "is_error", "isError", "interrupted", "session_id",
                                          "backgroundTaskId"))
            or response.get("success", True) is not True
            or any(type(response[k]) is not int or response[k] != 0
                   for k in ("exit_code", "exitCode") if k in response))


def edits(client, tool, data, response):
    if client == "codex" and tool == "apply_patch":
        if isinstance(response, str) and response.startswith("{"):
            try:
                response = loads(response)
            except ValueError:
                return set()
        if isinstance(response, dict):
            meta = response.get("metadata", {})
            if _failed(response) or not isinstance(meta, dict) or _failed(meta):
                return set()
            response = response.get("output")
        return _patch(data.get("command"), response)
    if (client != "claude" or tool not in ("Write", "Edit")
            or not isinstance(response, dict) or _failed(response)):
        return set()
    path = data.get("file_path")
    if not isinstance(path, str) or path != response.get("filePath"):
        return set()
    original = response.get("originalFile")
    if original is None:
        original = ""
    if tool == "Write":
        old, new = original, data.get("content")
    else:
        old, new = data.get("old_string"), data.get("new_string")
    if not all(isinstance(s, str) for s in (old, new, original)):
        return set()
    context = ""
    if tool == "Edit" and old:
        index = original.find(old)
        if index >= 0:
            context = original[max(0, index - 512):index] + original[index + len(old):index + len(old) + 512]
    return {_signal(path, old, new, context)} - {None}


def _stdout(response):
    # A process can print a convincing exit header even on failure. Only trust
    # a status carried separately by the client.
    if isinstance(response, dict) and not _failed(response):
        if "exit_code" in response or "exitCode" in response:
            return response.get("stdout", response.get("output"))
    return None


def activity(client, tool, data, response, cwd):
    if tool not in ("Bash", "PowerShell", "exec_command") or data.get("run_in_background"):
        return None
    command = data.get("cmd" if tool == "exec_command" else "command")
    if data.get("workdir", cwd) != cwd or not isinstance(command, str) or not command.strip():
        return None
    output = _stdout(response)
    if not isinstance(output, str) or MARKER not in output:
        return None
    rows = [line[len(MARKER):] for line in output.splitlines() if line.startswith(MARKER)]
    if len(rows) != 1 or len(rows[0]) > 2048:
        return None
    try:
        row = loads(rows[0])
    except ValueError:
        return None
    if (isinstance(row, dict) and row.keys() == FIELDS
            and all(isinstance(v, str) and re.fullmatch(r"[a-zA-Z0-9._:-]{1,64}", v) for v in row.values())
            and row["status"] in ("checked", "unresolved", "defect")):
        return row["status"]
    return None
