"""Compare Claude Code installed_plugins.json snapshots around an Assay update."""

import argparse
import json
from pathlib import Path
import sys

from install_json import unique_object


def invalid_constant(value):
    raise ValueError(value)


def neighbors(path):
    document = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                          parse_constant=invalid_constant)
    plugins = document["plugins"]
    if document["version"] != 2 or not isinstance(plugins, dict):
        raise ValueError
    for records in plugins.values():
        if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
            raise ValueError
    if not plugins.pop("assay@assay"):
        raise ValueError
    return document


def changes(before, after, path=""):
    if isinstance(before, dict) and isinstance(after, dict):
        for key in sorted(before.keys() | after.keys()):
            field = f"{path}[{json.dumps(key)}]"
            if key not in after:
                yield f"removed {field}"
            elif key not in before:
                yield f"added {field}"
            else:
                yield from changes(before[key], after[key], field)
    elif isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        for index, (old, new) in enumerate(zip(before, after)):
            yield from changes(old, new, f"{path}[{index}]")
    elif type(before) is not type(after) or before != after:
        yield f"changed {path}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.before.samefile(args.after):
            raise ValueError
        differences = list(changes(neighbors(args.before), neighbors(args.after)))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        print("Need separate installed_plugins.json v2 snapshots containing assay@assay.", file=sys.stderr)
        return 2
    if differences:
        print(*differences, sep="\n", file=sys.stderr)
        return 1
    print("Registry unchanged outside assay@assay.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
