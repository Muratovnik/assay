"""Capture one explicitly authorized command, not an agent runtime or sandbox.

Outputs are private, potentially sensitive evidence. Never publish them by
default. A successful command is not an acceptance verdict.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any, Sequence


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resolve_path(path: Path) -> Path:
    try:
        return path.resolve(strict=True)
    except RuntimeError as error:
        # Python 3.11 and 3.12 report a symlink loop as RuntimeError.
        raise ValueError(f"cannot resolve {path}: {error}") from error


def file_hashes(root: Path, inputs: Sequence[str]) -> dict[str, str]:
    result = {}
    for name in inputs:
        selected = root / name
        path = resolve_path(selected)
        path.relative_to(root)
        if not path.is_file():
            raise ValueError(f"not an input file: {name}")
        # Revisit the caller's path after execution, including link retargets.
        # Canonical keys would silently keep observing a link's former target.
        result[selected.relative_to(root).as_posix()] = digest(path.read_bytes())
    return result


def write_json(path: Path, document: Any) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(document, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def capture(argv: Sequence[str], *, cwd: Path, output_parent: Path,
            inputs: Sequence[str], timeout: float = 120) -> tuple[Path, dict[str, Any]]:
    """Execute argv without a shell; retain failed launches and partial outputs.

    The caller owns permission checks, credentials and process descendants.
    Only the direct child is terminated on timeout; descendant state is unknown.
    This limitation is explicit in every timed-out receipt, not a clean result.
    """
    if (not argv or any(not isinstance(s, str) or not s or "\0" in s for s in argv)
            or not inputs or not 0 < timeout < float("inf")):
        raise ValueError("require argv, at least one source input and a finite positive timeout")
    cwd = resolve_path(cwd)
    output_parent = resolve_path(output_parent)
    if not cwd.is_dir() or not output_parent.is_dir():
        raise ValueError("cwd and output parent must be existing directories")
    before = file_hashes(cwd, inputs)
    packet = Path(tempfile.mkdtemp(prefix="command-", dir=output_parent))
    intent = {"schema": 1, "argv": list(argv), "cwd": str(cwd),
              "inputs_before": before, "timeout_seconds": timeout,
              "capture_scope": "one direct process, not all native tool calls",
              "started_unix_ns": time.time_ns()}
    write_json(packet / "intent.json", intent)
    result: dict[str, Any] = {"schema": 1, "state": "launch-error", "exit_code": None,
                              "error": None, "effects": "not-enforced"}
    start = time.monotonic()
    with (packet / "stdout.bin").open("xb") as out, (packet / "stderr.bin").open("xb") as err:
        try:
            process = subprocess.Popen(list(argv), cwd=cwd, stdin=subprocess.DEVNULL,
                                       stdout=out, stderr=err, shell=False)
            try:
                result["exit_code"] = process.wait(timeout=timeout)
                result["state"] = "completed" if process.returncode == 0 else "failed"
            except subprocess.TimeoutExpired:
                process.kill()
                result["exit_code"] = process.wait()
                result["state"] = "timeout"
                result["effects"] = "direct child killed; descendants and side effects unverified"
        except OSError as error:
            result["error"] = f"{type(error).__name__}: {error}"
    result["elapsed_seconds"] = time.monotonic() - start
    after: dict[str, str | None] = {}
    for name in before:
        try:
            after[name] = file_hashes(cwd, [name])[name]
        except (OSError, ValueError):
            after[name] = None
    result["inputs_after"] = after
    result["changed_inputs"] = [name for name in before if before[name] != after[name]]
    result["limits"] = ["No filesystem, credential or network isolation.",
                        "Equal final hashes do not exclude transient writes or outside reads.",
                        "Exit zero is not proof of a correct oracle or a complete native trace."]
    write_json(packet / "result.json", result)
    manifest = {name: digest((packet / name).read_bytes())
                for name in ("intent.json", "result.json", "stdout.bin", "stderr.bin")}
    write_json(packet / "manifest.json", manifest)
    result = {**result, "manifest_sha256": digest((packet / "manifest.json").read_bytes())}
    return packet, result


def verify(packet: Path, expected_digest: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Read a receipt only against the digest retained outside its directory."""
    if packet.is_symlink():
        raise ValueError("linked receipt directory")
    manifest_path = packet / "manifest.json"
    if manifest_path.is_symlink() or digest(manifest_path.read_bytes()) != expected_digest:
        raise ValueError("receipt manifest differs from retained digest")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_names = {"intent.json", "result.json", "stdout.bin", "stderr.bin"}
    if not isinstance(manifest, dict) or set(manifest) != expected_names:
        raise ValueError("unexpected receipt inventory")
    if {p.name for p in packet.iterdir()} != expected_names | {"manifest.json"}:
        raise ValueError("receipt has unexpected files")
    for name, value in manifest.items():
        path = packet / name
        if path.is_symlink() or not path.is_file() or digest(path.read_bytes()) != value:
            raise ValueError(f"receipt drift: {name}")
    return (json.loads((packet / "intent.json").read_text(encoding="utf-8")),
            json.loads((packet / "result.json").read_text(encoding="utf-8")))


def check_reuse(packet: Path, expected_digest: str, *, argv: Sequence[str],
                cwd: Path, inputs: Sequence[str]) -> dict[str, Any]:
    """Compare a retained successful command with explicitly selected current inputs.

    Matching recorded inputs is not acceptance: the caller still owns input
    completeness, environment/dependency equivalence and oracle relevance.
    This function neither executes the command nor refreshes the old receipt.
    """
    if (isinstance(argv, (str, bytes)) or not argv
            or any(not isinstance(s, str) or not s or "\0" in s for s in argv)
            or isinstance(inputs, (str, bytes)) or not inputs
            or any(not isinstance(s, str) or not s for s in inputs)):
        raise ValueError("require an exact argv and nonempty source input list")
    intent, result = verify(packet, expected_digest)
    if (not isinstance(intent, dict) or not isinstance(result, dict)
            or type(intent.get("schema")) is not int or intent["schema"] != 1
            or type(result.get("schema")) is not int or result["schema"] != 1):
        raise ValueError("unsupported receipt schema")
    before = intent.get("inputs_before")
    if (not isinstance(before, dict) or not before
            or any(not isinstance(name, str) or not isinstance(value, str)
                   or len(value) != 64 or any(c not in "0123456789abcdef" for c in value)
                   for name, value in before.items())
            or not isinstance(intent.get("argv"), list) or not intent["argv"]
            or any(not isinstance(value, str) or not value for value in intent["argv"])
            or not isinstance(intent.get("cwd"), str) or not Path(intent["cwd"]).is_absolute()
            or not isinstance(result.get("inputs_after"), dict)
            or not isinstance(result.get("changed_inputs"), list)):
        raise ValueError("incomplete recorded command or inputs")
    cwd = resolve_path(cwd)
    current = file_hashes(cwd, inputs)
    if len(current) != len(inputs):
        raise ValueError("duplicate source input paths")
    mismatches = []
    if intent["argv"] != list(argv):
        mismatches.append("command")
    if intent["cwd"] != str(cwd):
        mismatches.append("working_directory")
    if set(before) != set(current):
        mismatches.append("input_population")
    if any(current[name] != before[name] for name in set(before) & set(current)):
        mismatches.append("input_bytes")
    if (result.get("state") != "completed" or type(result.get("exit_code")) is not int
            or result["exit_code"] != 0):
        mismatches.append("unsuccessful_run")
    if result["changed_inputs"] or result["inputs_after"] != before:
        mismatches.append("inputs_changed_during_run")
    return {"status": "not-reusable" if mismatches else "matching-recorded-inputs",
            "mismatches": mismatches, "inputs_checked": len(current),
            "command_executed": False, "acceptance_verified": False,
            "limits": ["Only the explicitly named input population was compared.",
                       "Environment, dependencies, external state and oracle relevance need owner review.",
                       "A retained digest establishes byte integrity, not trusted provenance or isolation."]}


def reuse_main(arguments: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=check_reuse.__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--cwd", type=Path, required=True)
    parser.add_argument("--input", action="append", required=True, dest="inputs")
    parser.add_argument("argv", nargs=argparse.REMAINDER)
    args = parser.parse_args(arguments)
    argv = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
    try:
        result = check_reuse(args.receipt, args.manifest_sha256, argv=argv,
                             cwd=args.cwd, inputs=args.inputs)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f"receipt reuse: unverified: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "matching-recorded-inputs" else 1


def main() -> int:
    if sys.argv[1:2] == ["reuse"]:
        return reuse_main(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="authorize this one command")
    parser.add_argument("--cwd", type=Path, required=True)
    parser.add_argument("--output-parent", type=Path, required=True)
    parser.add_argument("--input", action="append", required=True, dest="inputs")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("argv", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    argv = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
    if not args.execute:
        print(json.dumps({"state": "not-run", "argv": argv}, ensure_ascii=False))
        return 0
    try:
        packet, result = capture(argv, cwd=args.cwd, output_parent=args.output_parent,
                                 inputs=args.inputs, timeout=args.timeout)
    except (OSError, ValueError) as error:
        parser.exit(2, f"receipt: {error}\n")
    print(json.dumps({"packet": str(packet), **result}, ensure_ascii=False, indent=2))
    return 0 if result["state"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
