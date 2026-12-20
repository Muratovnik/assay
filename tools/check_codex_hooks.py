"""Compare Codex's reported Assay hook configuration with this checkout."""

import argparse
import asyncio
import json
import re
from contextlib import suppress
from pathlib import Path
import shutil
import sys

from install_json import unique_object


MANIFEST = Path(__file__).resolve().parents[1] / "hooks/codex.json"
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
        issues.append("Verify the installed package before reviewing trust. In a cached checkout, "
                      "git status can rewrite .git/index and change the package fingerprint.")
    return issues, next(iter(paths)) if not issues else None


def skill_path(manifest, name):
    if not re.fullmatch(r"[a-z0-9-]{1,64}", name):
        raise ValueError
    root = manifest.parents[1].resolve(strict=True)
    skill = root / "skills" / name / "SKILL.md"
    if (not manifest.is_file() or manifest.resolve(strict=True) != root / "hooks/codex.json"
            or skill.resolve(strict=True) != skill or not skill.is_file()):
        raise ValueError
    return skill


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


async def query(executable, cwd):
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

    try:
        async with asyncio.timeout(TIMEOUT):
            send({"id": 1, "method": "initialize", "params": {
                "clientInfo": {"name": "assay_hook_check", "version": "1"},
                "capabilities": {"experimentalApi": True},
            }})
            hello = await reply(process.stdout, 1)
            if not isinstance(hello["userAgent"], str):
                raise ValueError
            send({"method": "initialized", "params": {}})
            send({"id": 2, "method": "hooks/list", "params": {"cwds": [str(cwd)]}})
            return await reply(process.stdout, 2)
    finally:
        process.stdin.close()
        try:
            await asyncio.wait_for(finish(process), 2)
        except TimeoutError:
            with suppress(ProcessLookupError):
                process.kill()
            await asyncio.wait_for(finish(process), 2)
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--cwd", type=Path, default=Path("."))
    parser.add_argument("--skill-path", metavar="NAME",
                        help="print only the installed SKILL.md path after verifying the hook inventory")
    args = parser.parse_args(argv)
    try:
        cwd = args.cwd.resolve(strict=True)
        expected = expected_hooks()
        issues, manifest = inspect_hooks(asyncio.run(query(args.codex, cwd)), cwd, expected)
    except TimeoutError:
        print("Assay hook check timed out.", file=sys.stderr)
        return 2
    except (OSError, ValueError, LookupError, TypeError, AttributeError, RuntimeError):
        print("Cannot verify Assay hooks. Check the executable, directory and hooks/list support.",
              file=sys.stderr)
        return 2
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
