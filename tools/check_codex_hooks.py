"""Check Codex's Assay hooks and, with --revision, the package and optional profiles."""

import argparse
import asyncio
import json
import os
import re
from contextlib import suppress
from pathlib import Path
import shutil
import sys

from install_json import unique_object
from manifest_copy import UnusableInput, blob_id, git, installed_file, linked, revision_manifest, tree_differences


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "hooks/codex.json"
# Seconds for the answer and, counted anew, for the exit after it. The app server
# finishes its background plugin work before it exits, often for 5 s or more.
TIMEOUT = 15


def expected_hooks():
    definitions = json.loads(MANIFEST.read_text(encoding="utf-8"), object_pairs_hook=unique_object)["hooks"]
    expected = {}
    for name, groups in definitions.items():
        group, = groups
        handler, = group["hooks"]
        if handler["type"] != "command" or not handler["command"]:
            raise ValueError
        expected[name[0].lower() + name[1:]] = {
            "handlerType": "command", "command": handler["command"],
            "timeoutSec": handler["timeout"], "matcher": group.get("matcher"),
            "async": handler.get("async", False),
        }
    if not expected or len(expected) != len(definitions):
        raise ValueError
    return expected


def inspect_hooks(result, cwd, expected):
    entries = result["data"]
    if not isinstance(entries, list) or len(entries) != 1:
        raise ValueError
    entry = entries[0]
    if Path(entry["cwd"]) != cwd or entry["errors"] != [] or not isinstance(entry["hooks"], list):
        raise ValueError
    found = {}
    paths = set()
    for hook in entry["hooks"]:
        if hook["pluginId"] != "assay@assay":
            continue
        if "\0" in hook["sourcePath"]:
            raise ValueError
        path = Path(hook["sourcePath"])
        if not path.is_absolute() or path.parts[-2:] != ("hooks", "codex.json") or ".." in path.parts:
            raise ValueError
        paths.add(path)
        found.setdefault(hook["eventName"], []).append(hook)

    issues = []
    changed_trust = False
    if len(paths) > 1:
        issues.append("multiple Assay manifests")
    if found.keys() - expected.keys():
        issues.append("unexpected Assay handler")
    for event, definition in expected.items():
        matches = found.get(event, [])
        if len(matches) != 1:
            issues.append(f"{event} missing" if not matches else f"{event} duplicated")
            continue
        hook = matches[0]
        if hook["source"] != "plugin" or type(hook["enabled"]) is not bool:
            raise ValueError
        if not hook["enabled"]:
            issues.append(f"{event} disabled")
        trust = hook["trustStatus"]
        if trust not in ("trusted", "modified", "untrusted", "managed"):
            raise ValueError
        if trust != "trusted":
            issues.append(f"{event} {trust}")
            changed_trust |= trust == "modified"
        if hook["handlerType"] != "command":
            issues.append(f"{event} handler changed")
        else:
            for field, value in definition.items():
                actual = hook[field]
                if field == "matcher":
                    if actual is not None and not isinstance(actual, str):
                        raise ValueError
                elif type(actual) is not type(value):
                    raise ValueError
                if actual != value:
                    issues.append(f"{event} {field} changed")
    if changed_trust:
        issues.append("Verify the installed package with --revision before reviewing trust. In a cached "
                      "checkout, git status and git diff can rewrite .git/index and change the package fingerprint.")
    return issues, next(iter(paths)) if len(paths) == 1 else None


def profile_issues(commit):
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if os.path.lexists(home) and (linked(home) or not home.is_dir()):
        raise UnusableInput("invalid Codex home")
    commit, entries = revision_manifest(ROOT, commit)
    profiles = {path: expected for path, (mode, expected) in entries.items()
                if mode != "120000" and re.fullmatch(r"adapters/codex/agents/[a-z][a-z0-9._-]*\.toml", path)}
    if not profiles:
        raise UnusableInput("no Codex adapters")
    issues = []
    for path, expected in profiles.items():
        name = Path(path).name
        found = installed_file(home, f"agents/{name}")
        if found is None:
            print(f"Profile {name}: absent (optional)", file=sys.stderr)
            continue
        content = found[1]
        if isinstance(content, bytes):
            actual = blob_id(content, len(expected))
            if actual == expected:
                print(f"Profile {name}: current", file=sys.stderr)
                continue
            history = git(ROOT, "rev-list", "--objects", commit, "--", path)
            if f"{actual} {path}".encode() in history.splitlines():
                issues.append(f"Profile {name}: historical copy. See docs/how-to/upgrade-linked-install.md "
                              "to uninstall from the matching revision and reinstall from the target.")
                continue
        issues.append(f"Profile {name}: foreign or unknown in local history. Preserve local changes and "
                      "review the file before deciding whether to update.")
    if issues:
        issues.append("Preview from the target checkout: python -B tools/assay.py plan --client codex "
                      "--kind profile (default Codex home only).")
    return issues


def package_issues(manifest, revision):
    """Compare the reported package with a revision of this checkout, without running Git in the package."""
    if manifest is None:
        raise UnusableInput("Codex reports no single Assay installation")
    commit, differences = tree_differences(ROOT, revision, manifest.parents[1])
    if not differences:
        print(f"Installed files match {commit[:12]}. The cached Git metadata was not compared.", file=sys.stderr)
        return commit, []
    shown = differences[:20]
    if len(differences) > len(shown):
        shown.append(f"and {len(differences) - len(shown)} more")
    return commit, [f"Installed files differ from {commit[:12]}:", *shown]


def skill_path(manifest, name):
    if not re.fullmatch(r"[a-z0-9-]{1,64}", name):
        raise ValueError
    root = manifest.parents[1].resolve(strict=True)
    skill = root / "skills" / name / "SKILL.md"
    if (not manifest.is_file() or manifest.resolve(strict=True) != root / "hooks/codex.json"
            or skill.resolve(strict=True) != skill or not skill.is_file()):
        raise ValueError
    return skill


class NoAnswer(Exception):
    """A request ran out of time. The text names the request and quotes no protocol content."""


async def reply(stream, request_id):
    while line := await stream.readline():
        message = json.loads(line.decode("utf-8"), object_pairs_hook=unique_object)
        if not isinstance(message, dict) or "error" in message:
            raise ValueError
        if "id" not in message and "result" not in message and isinstance(message.get("method"), str):
            continue
        if type(message["id"]) is not int or message["id"] != request_id:
            raise ValueError
        if "method" in message or not isinstance(message["result"], dict):
            raise ValueError
        return message["result"]
    if request_id is not None:
        raise ValueError


async def finish(process):
    # Process exit can precede pipe closure. Keep the loop alive for both.
    try:
        await reply(process.stdout, None)
    except (ValueError, KeyError, RecursionError):
        invalid = True
        while await process.stdout.read(65536):
            pass
    else:
        invalid = False
    code = await process.wait()
    await process.stdin.wait_closed()
    if code:
        raise OSError
    if invalid:
        raise ValueError


async def stop(process, seconds):
    """Leave no app server running. Return what went wrong with its exit, or None."""
    process.stdin.close()
    try:
        await asyncio.wait_for(finish(process), seconds)
    except TimeoutError:
        with suppress(ProcessLookupError):
            process.kill()
        # The error code of a killed process says nothing new.
        with suppress(OSError, ValueError):
            await asyncio.wait_for(finish(process), 2)
        # A child of the app server can outlive it and hold the pipe. asyncio.subprocess
        # has no public way to let go of it.
        process._transport.close()
        return f"app-server did not exit within {seconds} seconds and was stopped"
    except OSError:
        return "app-server exited with an error"
    return None


async def query(executable, cwd):
    """The hooks/list answer, and what went wrong with the exit after it, or None."""
    if sys.platform == "win32":
        binary = shutil.which(executable)
        if not binary or Path(binary).suffix.lower() != ".exe":
            raise ValueError
        executable = str(Path(binary).absolute())
    process = await asyncio.create_subprocess_exec(
        executable, "app-server", cwd=cwd, stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        limit=4 * 1024 * 1024,
    )

    def send(message):
        process.stdin.write((json.dumps(message) + "\n").encode())

    method, answer = "initialize", None
    try:
        async with asyncio.timeout(TIMEOUT):
            send({"id": 1, "method": method, "params": {
                "clientInfo": {"name": "assay_hook_check", "version": "1"},
                "capabilities": {"experimentalApi": True},
            }})
            hello = await reply(process.stdout, 1)
            if not isinstance(hello["userAgent"], str):
                raise ValueError
            send({"method": "initialized", "params": {}})
            method = "hooks/list"
            send({"id": 2, "method": method, "params": {"cwds": [str(cwd)]}})
            answer = await reply(process.stdout, 2)
    except TimeoutError:
        raise NoAnswer(f"Codex app-server did not answer {method} within {TIMEOUT} seconds.") from None
    finally:
        try:
            # Without an answer there is no result to protect: stop a stuck process sooner.
            problem = await stop(process, TIMEOUT if answer is not None else 2)
        except ValueError:
            if answer is not None:
                raise
    return answer, problem


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--cwd", type=Path, default=Path("."))
    parser.add_argument("--skill-path", metavar="NAME",
                        help="print only the installed SKILL.md path after verifying the hook inventory")
    parser.add_argument("--revision", metavar="COMMIT",
                        help="also compare the installed files with this tag or commit of the checkout")
    parser.add_argument("--strict-profiles", action="store_true",
                        help="fail if an installed optional profile differs or cannot be checked with --revision")
    args = parser.parse_args(argv)
    if args.strict_profiles and args.revision is None:
        parser.error("--strict-profiles requires --revision")
    try:
        cwd = args.cwd.resolve(strict=True)
        expected = expected_hooks()
        answer, problem = asyncio.run(query(args.codex, cwd))
        issues, manifest = inspect_hooks(answer, cwd, expected)
    except NoAnswer as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, ValueError, LookupError, TypeError, AttributeError, RuntimeError):
        print("Cannot verify Assay hooks. Check the executable, directory and hooks/list support.",
              file=sys.stderr)
        return 2
    if problem:
        print(f"Codex answered hooks/list, but {problem}. The result is not confirmed. The answer showed:",
              *(issues or ["no differences from the expected hooks"]), sep="\n", file=sys.stderr)
        return 2
    if args.revision is not None:
        try:
            commit, differences = package_issues(manifest, args.revision)
            issues += differences
        except (UnusableInput, OSError, ValueError) as error:
            print(*issues, f"Cannot compare the installed files: {error}", sep="\n", file=sys.stderr)
            return 2
        try:
            warnings = profile_issues(commit)
        except (UnusableInput, OSError, ValueError, RuntimeError):
            print("Cannot verify optional Codex profiles. Check CODEX_HOME, agents and local Git history.",
                  file=sys.stderr)
            if args.strict_profiles:
                if issues:
                    print(*issues, sep="\n", file=sys.stderr)
                return 2
        else:
            if args.strict_profiles:
                issues += warnings
            elif warnings:
                print("Warning: optional Codex profiles differ.", *warnings, sep="\n", file=sys.stderr)
    if issues:
        print(*issues, sep="\n", file=sys.stderr)
        return 1
    if args.skill_path is not None:
        try:
            print(skill_path(manifest, args.skill_path))
        except (OSError, ValueError, RuntimeError):
            print("Cannot locate this skill in the reported Assay installation.", file=sys.stderr)
            return 2
        return 0
    print("Codex reports all declared Assay hooks enabled and trusted. Execution was not tested.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
