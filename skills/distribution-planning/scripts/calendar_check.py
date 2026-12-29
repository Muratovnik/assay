import argparse
import csv
from collections import defaultdict
from datetime import date
from pathlib import Path
import sys


DATED = {"scheduled", "deferred"}
STATUSES = DATED | {"excluded", "remainder"}


def rows(path, header):
    fields = header.split(",")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != fields:
            raise ValueError(f"{path}: expected {header}")
        count = 0
        for count, row in enumerate(reader, 1):
            if len(row) != len(fields) or any(not v.strip() for v in row[:2]):
                raise ValueError(f"{path}:{reader.line_num}: invalid row or missing pair")
            item, venue, *values = (v.strip() for v in row)
            yield (item, venue), values
        if not count:
            raise ValueError(f"{path}: no records")


def validate_day(day):
    if day and date.fromisoformat(day).isoformat() != day:
        raise ValueError(f"expected YYYY-MM-DD, got {day!r}")


def read_expectations(path):
    expected = {}
    for pair, (feed, rank, allowed, day) in rows(path, "item,venue,feed,rank,allowed,date"):
        validate_day(day)
        options = set(allowed.split("|"))
        if pair in expected or not feed or not options <= STATUSES:
            raise ValueError(f"{pair}: duplicate or invalid expectation")
        if day and not options <= DATED:
            raise ValueError(f"{pair}: fixed date requires a dated outcome")
        if rank and (not rank.isdecimal() or int(rank) < 1):
            raise ValueError(f"{pair}: expected a positive rank")
        expected[pair] = feed, int(rank or 0), options, day
    return expected


def conflicts(expected, actual):
    seen = set()
    feeds = defaultdict(list)
    for pair, (status, day, reason) in rows(actual, "item,venue,status,date,reason"):
        validate_day(day)
        if status not in STATUSES or bool(day) != (status in DATED):
            raise ValueError(f"{pair}: invalid status or date")
        if status != "scheduled" and not reason:
            raise ValueError(f"{pair}: missing reason")
        if pair in seen:
            yield f"duplicate {pair}"
        seen.add(pair)
        if pair not in expected:
            yield f"extra {pair}"
            continue
        feed, rank, options, fixed = expected[pair]
        if status not in options:
            yield f"{pair}: {status} outside {sorted(options)}"
        if fixed and day != fixed:
            yield f"{pair}: expected {fixed}, got {day}"
        if rank and day:
            feeds[feed].append((rank, day, pair))

    for pair in sorted(expected.keys() - seen):
        yield f"missing {pair}"
    for feed, placements in feeds.items():
        placements.sort()
        for earlier, later in zip(placements, placements[1:]):
            if earlier[0] < later[0] and earlier[1] >= later[1]:
                yield f"{feed}: {earlier[2]} must precede {later[2]}"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check calendar pairs, dates and feed order.")
    parser.add_argument("expected", type=Path)
    parser.add_argument("actual", type=Path)
    args = parser.parse_args(argv)
    try:
        expected = read_expectations(args.expected)
        errors = list(conflicts(expected, args.actual))
    except (OSError, ValueError, csv.Error) as error:
        print(error, file=sys.stderr)
        return 2
    if errors:
        print(*errors, sep="\n", file=sys.stderr)
        return 1
    print(f"Matched {len(expected)} pairs with supplied constraints.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
