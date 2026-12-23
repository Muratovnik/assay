"""Match the current Assay material in a visible result, then attribute it to a Claude recipient."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
from typing import NamedTuple

from .predicates import LOADED_SKILL, MAX_COMMAND, SHELLS

SKILLS = Path(__file__).resolve().parents[2] / "skills"
NAME = re.compile(r"(?:assay:)?([a-z][a-z0-9-]{0,63})")
REFERENCE = re.compile(r"[\w-]+(?:\.[\w-]+)*\.md")
NUMBER = re.compile(r"(?m)^[ \t]*\d{1,8}(?:\t|→)")


def source(skill: str, reference: str | None = None) -> str:
    """Expected method body or reference. Never open a path taken from a tool call."""
    if not isinstance(skill, str) or not NAME.fullmatch(skill) or ":" in skill:
        return ""
    if reference is not None and (not isinstance(reference, str) or not REFERENCE.fullmatch(reference)):
        return ""
    path = SKILLS / skill / ("SKILL.md" if reference is None else "references/" + reference)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""
    if reference is None and text.startswith("---\n"):
        # Claude's expansion omits the discovery metadata.
        text = text.partition("\n---\n")[2]
    return text.strip("\n")


def revision(body: str) -> str:
    """Fingerprint the very text matched in a result, without reopening its source."""
    return hashlib.sha256(body.encode()).hexdigest()


def contains(output: str, expected: str) -> bool:
    """Match complete lines, allowing a numbered Read or other files in the same output."""
    if not isinstance(output, str) or not isinstance(expected, str) or not expected.strip():
        return False
    body = "\n" + expected.replace("\r\n", "\n").strip("\n") + "\n"
    visible = "\n" + output.replace("\r\n", "\n") + "\n"
    return body in visible or body in NUMBER.sub("", visible)


def prompt(entry, content):
    """A user entry that starts a turn, independently of how much text can be extracted."""
    if entry.get("isMeta") or entry.get("isCompactSummary") or entry.get("isVisibleInTranscriptOnly"):
        return False
    if isinstance(content, str):
        return True
    if not isinstance(content, list):
        return False
    blocks = [block for block in content if isinstance(block, dict)]
    return (any(block.get("type") == "text" for block in blocks)
            and not any(block.get("type") == "tool_result" for block in blocks))


def packet(entry, content):
    """A message from the coordinator starts a resumed subagent's next packet."""
    origin = entry.get("origin")
    return entry.get("isMeta") is True and (
        (isinstance(origin, dict) and origin.get("kind") == "coordinator")
        or (isinstance(content, str) and content.lstrip().startswith("The coordinator sent a message")))


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list) and all(isinstance(part, dict) and part.get("type") == "text"
                                         and isinstance(part.get("text"), str) for part in content):
        return "\n".join(part["text"] for part in content)
    return ""


def _targets(tool, data, wanted):
    if tool == "Skill":
        name = data.get("skill")
        match = NAME.fullmatch(name.strip()) if isinstance(name, str) else None
        return wanted & {(match[1], None)} if match else set()
    if tool != "Read" and tool not in SHELLS:
        return set()
    read = tool == "Read"
    return path_targets(data.get("file_path" if read else "command"), wanted, read=read)


def path_targets(value, wanted, *, read=False):
    """Match a single Read path or bounded path mentions within a shell command."""
    if not isinstance(value, str):
        return set()
    value = value[:MAX_COMMAND].replace("\\", "/")
    if "skills/" not in value:
        return set()
    if read and (match := LOADED_SKILL.search("/" + value)):
        return wanted & {(match[1], None)}
    found = set()
    for skill, ref in wanted:
        suffix = f"skills/{skill}/" + ("references/" + ref if ref else "SKILL.md")
        if read:
            matches = value == suffix or value.endswith("/" + suffix)
        else:
            matches = re.search(r"(?<![\w.-])" + re.escape(suffix) + r"(?![\w./-])", value)
        if matches:
            found.add((skill, ref))
    return found


class Outcome(NamedTuple):
    prompt: str | None
    error: bool
    text: str
    cwd: str | None
    metadata: object


class Turn:
    """Hold one turn until older calls can no longer make an id ambiguous."""

    def __init__(self):
        self.entries = []
        self.calls = {}
        self.results = {}

    def add(self, entry, content, current):
        self.entries.append((entry, content))
        kind = entry.get("type")
        message = entry.get("message")
        if not isinstance(content, list) or message.get("role", kind) != kind:
            return
        prompt_id = entry.get("promptId", entry.get("prompt_id"))
        for block in content:
            if not isinstance(block, dict):
                continue
            if kind == "assistant" and block.get("type") == "tool_use":
                ident = block.get("id")
                if isinstance(ident, str) and ident:
                    if ident == current:
                        self.results.clear()  # A later result was not available at this decision.
                    self.calls[ident] = None if ident in self.calls else (block, prompt_id)
            if kind == "user" and block.get("type") == "tool_result":
                ident = block.get("tool_use_id")
                if isinstance(ident, str) and ident:
                    if ident in self.calls:
                        # A result before this call belongs to an earlier attempt with the same id.
                        self._pair(ident)
                    result = Outcome(prompt_id, block.get("is_error", False), _text(block.get("content")),
                                     entry.get("cwd"), entry.get("toolUseResult"))
                    if ident in self.results and self.results[ident] != result:
                        self.results[ident] = None
                    else:
                        self.results[ident] = result

    def _pair(self, ident):
        call = self.calls.pop(ident)
        result = self.results.pop(ident, None)
        if call and result:
            block, request = call
            if request is None or result.prompt is None or request == result.prompt:
                block[_OUTCOME] = result._replace(prompt=request if request is not None else result.prompt)

    def paired(self):
        for ident in list(self.calls):
            self._pair(ident)
        return self.entries


# This key cannot come from JSON, even when a tool supplies its own result fields.
_OUTCOME = object()


def outcome(block):
    return block.get(_OUTCOME)


class Reads:
    """One bounded, newest-first scan for (skill, reference or None) in one agent's context.

    Only the outer tool_result is evidence. The structured toolUseResult may hold
    text that was withheld, redirected or cut. A packet or attachment can supply
    the same material without proving a fresh access to the original.
    """

    def __init__(self, wanted, *, event=None):
        self.wanted = set(wanted)
        self.event = event or {}
        self.confirmed = set()
        self.supplied = set()
        self.attempted = set()
        self.failed = set()
        self.current_turn = True
        self.whole = False  # Set by a scan that reached the start of the context or its latest compaction.
        self._expected = {}

    @property
    def available(self):
        return {name for name, ref in self.confirmed | self.supplied if ref is None}

    @property
    def revisions(self):
        return {name: revision(self._expected[name, None]) for name in self.available}

    def in_directory(self, entry):
        return "cwd" not in entry or entry["cwd"] == self.event.get("cwd")

    def owns(self, entry, *, check_cwd=True):
        """Use the host's per-agent transcript, rejecting conflicting explicit identities."""
        if entry.get("isVisibleInTranscriptOnly") or entry.get("isCompactSummary"):
            return False
        agent = self.event.get("agent_id")
        if (entry.get("isSidechain") and not agent) or (agent and entry.get("isSidechain") is False):
            return False
        if check_cwd and not self.in_directory(entry):
            return False
        for field, key in (("agentId", "agent_id"), ("sessionId", "session_id"), ("agentType", "agent_type")):
            actual = entry.get(field, entry.get(key))
            if actual is not None and actual != self.event.get(key):
                return False
        return True

    def _match(self, pair, output, *, supplied=False):
        if not output or pair not in self.wanted or pair in self.confirmed:
            return
        if pair not in self._expected:
            self._expected[pair] = source(*pair)
        if contains(output, self._expected[pair]):
            (self.supplied if supplied else self.confirmed).add(pair)

    def _call(self, block):
        """Return the call id only when its later matching result reports success."""
        data, ident = block.get("input"), block.get("id")
        if not isinstance(data, dict) or not isinstance(block.get("name"), str):
            return
        targets = _targets(block["name"], data, self.wanted)
        latest = targets - self.attempted
        self.attempted.update(targets)
        result = outcome(block)
        if not result or (result.cwd is not None and result.cwd != self.event.get("cwd")):
            return
        if result.error is True and self.current_turn and block["name"] in ("Read", "Skill"):
            current = self.event.get("prompt_id")
            if not current or result.prompt in (None, current):
                self.failed.update(latest)
        elif result.error is False:
            for pair in targets:
                self._match(pair, result.text)
            return ident

    def observe(self, entry):
        """Consume one entry, returning its successful call ids. Stop at the latest compact boundary."""
        if not self.owns(entry, check_cwd=False):
            return ()
        kind = entry.get("type")
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not self.in_directory(entry):
            return ()
        attachment = entry.get("attachment")
        if kind == "attachment" and isinstance(attachment, dict) and attachment.get("type") == "invoked_skills":
            skills = attachment.get("skills")
            for skill in skills if isinstance(skills, list) else ():
                name = skill.get("name") if isinstance(skill, dict) else None
                match = NAME.fullmatch(name) if isinstance(name, str) else None
                if match:
                    self._match((match[1], None), _text(skill.get("content")), supplied=True)
            return ()
        if not isinstance(message, dict) or message.get("role", kind) != kind:
            return ()
        blocks = [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []
        current = self.event.get("tool_use_id")
        if kind == "assistant" and current and any(
                block.get("type") == "tool_use" and block.get("id") == current for block in blocks):
            # The action and the other calls in its batch preceded all their results.
            self.confirmed.clear()
            self.supplied.clear()
            self.attempted.clear()
            self.failed.clear()
            return ()
        completed = []
        for block in blocks:
            if kind == "assistant" and block.get("type") == "tool_use":
                ident = self._call(block)
                if ident:
                    completed.append(ident)
        if kind == "user" and (text := _text(content)):
            if "\n#" in "\n" + text:
                for pair in self.wanted - self.confirmed - self.supplied:
                    self._match(pair, text, supplied=True)
        return tuple(completed)
