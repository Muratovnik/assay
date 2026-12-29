"""Receiver-side checks. The caller supplies the independent source and observations."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import IntEnum


class Status(IntEnum):
    CONFIRMED = 0
    MISMATCH = 1
    UNKNOWN = 2


Link = tuple[str, ...]


@dataclass(frozen=True)
class Comparison:
    status: Status
    missing: tuple[Link, ...] = ()
    extra: tuple[Link, ...] = ()


def _counts(rows: Iterable[Link]) -> Counter[Link]:
    if isinstance(rows, (str, bytes)):
        raise ValueError("expected rows")
    counts: Counter[Link] = Counter()
    for row in rows:
        if not isinstance(row, tuple) or not row or not all(isinstance(s, str) and s.strip() for s in row):
            raise ValueError("incomplete link")
        counts[row] += 1
    return counts


def compare_links(*, expected: Iterable[Link], observed: Iterable[Link],
                  excluded: Iterable[Link] = ()) -> Comparison:
    """Only the receiver can supply exclusions. Each consumes one expected occurrence.

    An observed empty inventory is different from an unavailable observation.
    """
    try:
        required = _counts(expected)
        actual = _counts(observed)
        actual.update(_counts(excluded))
    except (TypeError, ValueError):
        return Comparison(Status.UNKNOWN)
    if not required or len({len(row) for row in required.keys() | actual.keys()}) != 1:
        return Comparison(Status.UNKNOWN)
    missing = tuple(sorted((required - actual).elements()))
    extra = tuple(sorted((actual - required).elements()))
    return Comparison(Status.MISMATCH if missing or extra else Status.CONFIRMED, missing, extra)
