"""Build a local Copilot trial from an existing agent-plugin delivery commit.

Run python -B -m tools.copilot_package COMMIT NEW_FOLDER in the matching release.
No other directory package or release command uses this experiment.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from collections.abc import Callable
from functools import cache
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import tempfile

import yaml

from . import assay, plugin_package as packages
from .asset_formats import ContractError, FRONTMATTER, yaml_mapping
from .manifest_copy import (
    UnusableInput, check_path, linked, new_directory, read_blobs, revision_manifest,
)
from .skill_resources import OPTIONAL_SKILLS, local_target, markdown_targets

COPILOT = packages.Package(manifests=("plugin.json",), required=("README.md", "LICENSE", packages.LOGO))
PEERS = "assets/peers"


def _entry(text: str, skill: str) -> str:
    """Keep the original method. Its dependencies will now be local resources."""
    header = FRONTMATTER.match(text)
    if not header:
        raise ContractError(f"{skill}: missing frontmatter")
    values = yaml_mapping(header["body"], label=skill)
    if values.get("name") != skill:
        raise ContractError(f"{skill}: different skill name in frontmatter")
    metadata = values.get("metadata", {})
    if OPTIONAL_SKILLS not in metadata:
        return text
    del metadata[OPTIONAL_SKILLS]
    if not metadata:
        del values["metadata"]
    rendered = yaml.safe_dump(values, allow_unicode=True, sort_keys=False, width=4096)
    if yaml_mapping(rendered, label=skill) != values:
        raise ContractError(f"{skill}: frontmatter changed when rendered")
    return "---\n" + rendered + "---\n" + text[header.end():]


def _links(name: str, text: str, targets: list[str]) -> dict[str, str]:
    """Only rewrite plain inline destinations confirmed by the CommonMark parser."""
    result = {}
    for href, count in Counter(targets).items():
        path = local_target(href)
        if not path:
            continue
        if path != href.partition("#")[0] or text.count(f"]({href})") != count:
            raise ContractError(f"{name}: ambiguous or unsupported link {href!r}")
        result[href] = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
    return result


def _destination(name: str, owner: str) -> str:
    peer, local = name.split("/", 1)
    if peer == owner:
        return local
    return f"{PEERS}/{peer}/" + ("method.md" if local == "SKILL.md" else local)


def _rewrite(text: str, source: str, targets: dict[str, str], owner: str,
             parsed: Callable[[str], list[str]]) -> str:
    parent = posixpath.dirname(_destination(source, owner))
    changes = {}
    for href, target in targets.items():
        path = posixpath.relpath(_destination(target, owner), parent or ".")
        original, separator, fragment = href.partition("#")
        if path != original:
            changes[href] = path + separator + fragment
    if not changes:
        return text
    # One pass prevents a new address from being rewritten as an old one.
    pattern = r"\]\((" + "|".join(map(re.escape, changes)) + r")\)"
    result = re.sub(pattern, lambda m: "](" + changes[m[1]] + ")", text)
    if parsed(result) != [changes.get(href, href) for href in parsed(text)]:
        raise ContractError(f"{source}: changed link sequence")
    return result


def local_skills(files: dict[str, bytes], skills: set[str]) -> dict[str, bytes]:
    """Project validated skills/ contents into independently navigable folders."""
    if not skills or {n for n in files if posixpath.basename(n).casefold() == "skill.md"} != {
        f"{s}/SKILL.md" for s in skills
    }:
        raise ContractError("missing or extra skill entry")
    parsed = cache(markdown_targets)
    own = defaultdict(set)
    support = defaultdict(set)
    targets = {}
    docs = {}
    for name, data in files.items():
        check_path(name)
        peer, _, local = name.partition("/")
        if peer not in skills or not local or local.casefold().startswith(PEERS + "/"):
            raise ContractError(f"unexpected skill resource {name}")
        own[peer].add(name)
        if name.endswith(".md"):
            text = data.decode("utf-8")
            docs[name] = _entry(text, peer) if local == "SKILL.md" else text
            targets[name] = _links(name, docs[name], parsed(docs[name]))
        elif not local.startswith("agents/"):
            # Scripts, imports and assets may be mentioned only in code examples.
            support[peer].add(name)

    projected = {}
    seen = set()
    for owner in sorted(skills):
        pending = set(own[owner])
        visited = set()
        while pending:
            name = pending.pop()
            if name in visited:
                continue
            if name not in files:
                raise ContractError(f"{owner}: unavailable resource {name!r}")
            visited.add(name)
            pending.update(support[name.split("/", 1)[0]] - visited)
            destination = f"{owner}/{_destination(name, owner)}"
            if destination.casefold() in seen:
                raise ContractError(f"ambiguous destination {destination}")
            seen.add(destination.casefold())
            data = files[name]
            if name in docs:
                pending.update(targets[name].values())
                data = _rewrite(docs[name], name, targets[name], owner, parsed).encode("utf-8")
            projected[destination] = data
    return dict(sorted(projected.items()))


def build(revision: str, output: Path) -> None:
    root = assay.ROOT
    version = assay.parse_version(root)
    skills = {asset.name for asset in assay.skill_assets(assay.load_catalog(root))}
    commit, entries = revision_manifest(root, revision)
    selected = {}
    for path, (mode, oid) in entries.items():
        if not path.startswith("agent-plugin/"):
            continue
        name = path.removeprefix("agent-plugin/")
        check_path(name)
        if mode == "120000" or "evals" in PurePosixPath(name).parts:
            raise ContractError(f"unexpected package input {name}")
        selected[name] = oid
    if not selected:
        raise ContractError("expected an agent-plugin directory in the delivery commit")
    blobs = read_blobs(root, set(selected.values()))
    source = {name: blobs[oid] for name, oid in selected.items()}
    if source.get("plugin.json") != assay.codex_plugin(version, portable=True):
        raise ContractError("delivery manifest differs from this release")
    if any(linked(p) for p in output.absolute().parents if os.path.lexists(p)):
        raise ContractError("linked output parent")
    with new_directory(output, root / "skills") as stage:
        with tempfile.TemporaryDirectory(dir=stage.parent) as temp:
            original = Path(temp)
            packages.write_files(original, source)
            problems = packages.package_problems(original, packages.AGENT_PLUGIN, skills, version)
            if problems:
                raise ContractError("\n".join(problems))
        resources = {name.removeprefix("skills/"): data for name, data in source.items()
                     if name.startswith("skills/")}
        files = {name: source[name] for name in COPILOT.manifests + COPILOT.required}
        files.update({"skills/" + name: data for name, data in local_skills(resources, skills).items()})
        packages.write_files(stage, files)
        problems = packages.package_problems(stage, COPILOT, skills, version)
        if problems:
            raise ContractError("\n".join(problems))
    print(f"{commit} -> {output} ({len(skills)} skills, {len(files)} files, {sum(map(len, files.values()))} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", help="local commit on the delivery branch")
    parser.add_argument("output", type=Path, help="new directory outside the skill sources")
    args = parser.parse_args()
    try:
        build(args.revision, args.output)
    except (OSError, ValueError, UnusableInput) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
