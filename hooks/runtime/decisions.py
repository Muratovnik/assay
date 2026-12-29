"""Recheck a receiver's own decisions before use, including after a handoff.

The receiving program owns the decision objects and the revision reader.
Neither is deserialized from a submission or the local review log.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from runtime.acceptance import Status


@dataclass(frozen=True)
class Revision:
    source: str
    version: str


@dataclass(frozen=True)
class Check:
    status: Status
    changed: tuple[Revision, ...] = ()
    unavailable: tuple[str, ...] = ()


@dataclass
class Decision:
    """Revisions used by a check, captured when it ran, including its inputs."""

    condition: Revision
    result: Revision
    method: Revision
    outcome: Status
    requires: tuple[Decision, ...] | None
    _retired: Check | None = field(default=None, init=False, repr=False)

    def current(self, read) -> Check:
        """Read the authorities even with zero notifications. Once stale, recheck afresh."""
        versions = {}
        visiting = set()

        def verify(node):
            if node._retired is not None:
                return node._retired
            if id(node) in visiting or node.requires is None:
                return Check(Status.UNKNOWN, unavailable=("dependencies",))
            visiting.add(id(node))
            missing, changed = set(), set()
            status = node.outcome
            for other in node.requires:
                prior = verify(other)
                status = max(status, prior.status)
                missing.update(prior.unavailable)
                changed.update(prior.changed)
            for item in (node.condition, node.result, node.method):
                if item.source not in versions:
                    try:
                        versions[item.source] = read(item.source)
                    except (LookupError, OSError, ValueError):
                        versions[item.source] = None
                version = versions[item.source]
                if not item.source or not item.version or not isinstance(version, str) or not version.strip():
                    missing.add(item.source)
                elif item.version != version:
                    changed.add(item)
            visiting.remove(id(node))
            if missing or changed:
                node._retired = Check(Status.UNKNOWN, tuple(sorted(changed, key=lambda x: (x.source, x.version))),
                                      tuple(sorted(missing)))
                return node._retired
            return Check(status)

        return verify(self)


@dataclass
class Delivery:
    """One already issued result. Keep separate state per authorized recipient."""

    decision: Decision
    correction: Check | None = field(default=None, init=False)
    delivered: bool = field(default=False, init=False)
    repaired: bool = field(default=False, init=False)

    def before_use(self, read) -> Check:
        check = self.decision.current(read)
        if check.status != Status.CONFIRMED:
            self.correction = check
        return check

    def follow_up(self, *, notify, repair=None) -> bool:
        """Retry only outstanding effects. Supply repair only for authorized safe changes."""
        if self.correction is None:
            return False
        if not self.delivered:
            self.delivered = self._acknowledged(notify)
        if self.delivered and not self.repaired and repair is not None:
            self.repaired = self._acknowledged(repair)
        return self.delivered and self.repaired

    def _acknowledged(self, action):
        try:
            return action(self.decision.result, self.correction) is True
        except OSError:
            return False
