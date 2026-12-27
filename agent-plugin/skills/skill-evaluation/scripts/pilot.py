from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from typing import Callable, Iterable


TOOL_MODELS = {"claude-haiku-5-5": ("WebSearch", "webSearchRequests")}
TOKEN_FIELDS = ("inputTokens", "cacheCreationInputTokens", "cacheReadInputTokens", "outputTokens")


def amount(value) -> Decimal:
    if type(value) not in (int, float, Decimal):
        raise ValueError("missing or nonnumeric cost")
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError("invalid cost")
    return result


@dataclass(frozen=True)
class Claude:
    model: str
    effort: str
    permission: str
    max_turns: int

    def launch(self):
        if (not self.model.startswith("claude-") or not self.model.removeprefix("claude-")
                or not self.model.isascii()
                or any(c.isspace() for c in self.model)
                or self.effort not in {"low", "medium", "high", "xhigh", "max"}
                or self.permission not in {"default", "dontAsk", "plan"}
                or type(self.max_turns) is not int or self.max_turns < 1):
            raise ValueError("explicit model, effort, non-auto permissions and turn limit required")
        return (("-p", "--model", self.model, "--effort", self.effort,
                 "--permission-mode", self.permission, "--max-turns", str(self.max_turns),
                 "--verbose", "--output-format", "stream-json"),
                {"CLAUDE_CODE_DISABLE_ADVISOR_TOOL": "1"})

    def inspect(self, events: Iterable[dict], transcript: dict):
        self.launch()
        session = None
        result = None
        calls = {}
        for event in events:
            if result is not None:
                raise ValueError("events after result")
            if event.get("advisorModel"):
                raise ValueError("unexpected advisor")
            if event["type"] == "system" and event.get("subtype") == "init":
                if (session or not event.get("session_id") or event.get("model") != self.model
                        or event.get("permissionMode") != self.permission):
                    raise ValueError("unexpected init")
                session = event["session_id"]
            elif event["type"] in ("assistant", "result"):
                if not session or event.get("session_id") != session or event.get("parent_tool_use_id"):
                    raise ValueError("unexpected session")
                if event["type"] == "result":
                    result = event
                    continue
                message = event["message"]
                if message["model"] != self.model:
                    raise ValueError("unexpected assistant model")
                for block in message["content"]:
                    if block["type"] == "tool_use":
                        ident, name = block["id"], block["name"]
                        if not ident or calls.setdefault(ident, name) != name:
                            raise ValueError("invalid tool call")
        if not result or result.get("is_error") is not False or result.get("subtype") != "success":
            raise ValueError("missing or failed result")
        if (transcript["advisorModel"] != [] or set(transcript["models"]) != {self.model}
                or set(transcript["effort"] + transcript["perTurnEffort"]) != {self.effort}):
            raise ValueError("unexpected advisor, model or effort")
        usage = result["modelUsage"]
        if self.model not in usage:
            raise ValueError("missing primary model")
        counts = Counter(calls.values())
        for model, row in usage.items():
            if any(type(row[k]) is not int or row[k] < 0 for k in TOKEN_FIELDS):
                raise ValueError("invalid token counts")
            if model != self.model:
                if model not in TOOL_MODELS:
                    raise ValueError("unnamed model")
                tool, field = TOOL_MODELS[model]
                if type(row.get(field)) is not int or not 0 < row[field] <= counts[tool]:
                    raise ValueError("unattributed tool usage")
        cost = amount(result["total_cost_usd"])
        subtotal = sum(amount(row["costUSD"]) for row in usage.values())
        if abs(cost - subtotal) > Decimal("0.00000001"):
            raise ValueError("inconsistent costs")
        return session, max(cost, subtotal), usage


class Series:
    def __init__(self, client: Claude, *, budget: Decimal, sessions: int):
        if type(sessions) is not int or sessions < 1 or not amount(budget):
            raise ValueError("positive budget and session count required")
        self.client = client
        self.remaining = amount(budget)
        self.sessions = sessions
        self.receipts = {}
        self.stopped = False

    @property
    def token_totals(self) -> dict[str, int]:
        totals = dict.fromkeys(TOKEN_FIELDS, 0)
        for usage in self.receipts.values():
            for row in usage.values():
                for field in TOKEN_FIELDS:
                    totals[field] += row[field]
        return totals

    def run(self, execute: Callable, *, enforced_max: Decimal):
        reserve = amount(enforced_max)
        if self.stopped or not self.sessions or not reserve or self.remaining < reserve:
            raise ValueError("series stopped or insufficient reservation")
        args, env = self.client.launch()
        self.stopped = True
        self.remaining -= reserve
        self.sessions -= 1
        events, transcript = execute(args, env, reserve)
        session, cost, usage = self.client.inspect(events, transcript)
        if session in self.receipts or cost > reserve:
            raise ValueError("repeated session or external cap exceeded")
        self.receipts[session] = {model: row.copy() for model, row in usage.items()}
        self.remaining += reserve - cost
        self.stopped = False
        return usage

@dataclass(frozen=True)
class Skill:
    name: str
    path: str
    description: str
    content: bytes
    active: bool

    def identity(self, roots):
        if (not self.name.strip() or not self.path.strip() or not self.content
                or type(self.active) is not bool or not isinstance(self.description, str)
                or not self.description.strip()):
            raise ValueError("incomplete skill evidence")
        root, sep, suffix = self.path.replace("\\", "/").partition("/")
        if root in roots:
            if not isinstance(roots[root], str) or not roots[root].strip():
                raise ValueError("empty skill root")
            root = roots[root].replace("\\", "/").rstrip("/")
        elif root.startswith("r") and root[1:].isdigit():
            raise ValueError("unresolved skill root")
        return (self.name, root + sep + suffix, self.description,
                sha256(self.content).hexdigest(), self.active)


@dataclass(frozen=True)
class Exposure:
    model: str
    effort: str
    permission: str
    roots: dict[str, str]
    skills: tuple[Skill, ...]

    def identity(self):
        if not (self.model and self.effort and self.permission and self.skills):
            raise ValueError("missing exposure evidence")
        return (self.model, self.effort, self.permission,
                tuple(skill.identity(self.roots) for skill in self.skills))


def require_match(left: Exposure, right: Exposure):
    if left.identity() != right.identity():
        raise ValueError("unmatched pilot conditions")


def require_calibration(tasks: dict[str, dict[str, str]],
                        observations: Iterable[tuple[str, str, str]],
                        *, visible: Iterable[str]) -> None:
    """Compare frozen answer identities with separately observed control grades."""
    verdicts = {"original": "pass", "alternative": "pass",
                "shortcut": "fail", "incomplete": "unknown"}
    expected = {}
    exposed = set(visible)
    if not tasks:
        raise ValueError("empty calibration")
    for task, controls in tasks.items():
        if not task.strip() or controls.keys() != verdicts.keys():
            raise ValueError("missing or unexpected control")
        for role, digest in controls.items():
            key = task, digest
            if not digest.strip() or key in expected or digest in exposed:
                raise ValueError("missing, repeated or exposed control")
            expected[key] = verdicts[role]
    for task, digest, verdict in observations:
        key = task, digest
        if key not in expected or expected.pop(key) != verdict:
            raise ValueError("unexpected control or wrong verdict")
    if expected:
        raise ValueError("missing calibration observations")
