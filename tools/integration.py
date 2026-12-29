"""Run once in a clean, disposable candidate checkout, from a trusted copy of this file."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


# These programs, their tests and their dependencies define the decision.
# Catalog entries and projected files are inputs to inspect and may change.
PROTECTED = (
    "tools", ".github/workflows/check.yml", ".gitattributes", "requirements-tools.txt",
    # tools/assay.py also loads the rule validator from the runtime.
    "hooks/runtime/activation.py", "hooks/runtime/acceptance.py", "hooks/runtime/__init__.py",
    ":(glob)skills/*/evals/**/*.py",
    # Python -m searches the checkout before the standard library.
    ":(glob,icase)*.py", ":(glob,icase)*.pyc", ":(glob,icase)*/__init__.py",
    ":(glob,icase)*.pyd", ":(glob,icase)*.so", ":(icase)unittest",
)
PLAN = ("tools/compatibility_fixture.py",)
SUCCESS = {
    ("tools/check.py",): "check: PASS",
    ("tools/catalog_docs.py", "--check"): "catalog document: PASS",
    ("tools/assay.py", "render", "--check"): "render: PASS",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", "--no-replace-objects", *args])


def require_checkout(candidate: str) -> None:
    status = git("status", "--porcelain=v2", "--branch", "--ignored=matching",
                 "--untracked-files=normal").splitlines()
    if (f"# branch.oid {candidate}".encode() not in status
            or any(not row.startswith(b"# ") and row != b"! .cache/" for row in status)):
        raise ValueError(f"expected a clean checkout of {candidate}")


def load_checks(base: str):
    # Load only the accepted modules, then discard their files before any gate
    # runs. No writable checkout of the accepted repository is required.
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        for name in ("tools/check.py", "tools/native_links.py",
                     "hooks/runtime/__init__.py", "hooks/runtime/acceptance.py"):
            target = path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git("show", f"{base}:{name}"))
        sys.path.insert(0, str(path / "tools"))
        import check
        import native_links
    return check, native_links


def run(base: str, candidate: str) -> int:
    for revision in (base, candidate):
        if (not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision)
                or git("cat-file", "-t", revision).strip() != b"commit"):
            raise ValueError("two full Git commit ids required")
    if git("rev-parse", "--show-prefix").strip():
        raise ValueError("start in the candidate checkout root")
    if git("show", f"{base}:tools/integration.py") != Path(__file__).read_bytes():
        raise ValueError("runner differs from the accepted revision")
    require_checkout(candidate)
    changes = git("diff", "--name-only", "--no-renames", base, candidate, "--", *PROTECTED)
    if changes:
        print("Checks changed without approval:\n" + changes.decode(errors="replace"))
        return 1
    check, links = load_checks(base)
    root = Path.cwd().resolve(strict=True)
    scratch = root / ".cache/audit-eval-tests"
    home = scratch / "empty-home"
    launch = (*PLAN, "--plan", str(home))
    gates = [(label, launch if args == PLAN else args) for label, args in check.GATES]
    unknown = False

    def assess(args, result):
        nonlocal unknown
        require_checkout(candidate)
        passed, status = check.verdict(args, result)
        if result.returncode:
            if result.returncode != 1:
                unknown = True
            return False, status
        if args == launch:
            try:
                rows = json.loads(result.stdout)
                outcome, detail = links.compare_plan(root, home, rows)
                if outcome != links.Status.UNKNOWN:
                    return outcome == links.Status.CONFIRMED, detail
            except ValueError:
                pass
        elif args[:2] == check.UNITTEST:
            if passed:
                return True, status
        elif args in SUCCESS:
            if result.stdout.strip() == SUCCESS[args]:
                return True, status
        elif args == ("tools/eval_assets.py", "check"):
            try:
                report = json.loads(result.stdout)
                if isinstance(report, dict) and report:
                    return True, status
            except ValueError:
                pass
        else:
            raise ValueError(f"missing result rule for {args}")
        unknown = True
        return False, "UNKNOWN (no valid result)"

    result = check.run_gates(gates, root=root, scratch=scratch, assess=assess,
                             title="required gates")
    return 2 if unknown else result


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or not sys.flags.isolated:
            raise ValueError("run python -I -B integration.py BASE_COMMIT CANDIDATE_COMMIT")
        for key in ("PYTHONPATH", "PYTHONHOME"):
            os.environ.pop(key, None)
        code = run(*sys.argv[1:])
    except (OSError, ValueError, subprocess.SubprocessError, ImportError, KeyboardInterrupt) as error:
        print(f"integration unavailable: {error}", file=sys.stderr)
        code = 2
    print(f"integration {sys.argv[1:]}: {('confirmed', 'mismatch', 'unknown')[code]}")
    raise SystemExit(code)
