"""Build the skills-only OpenAI directory package from the checked collection."""

from __future__ import annotations

import io
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

if __package__:
    from .asset_formats import ContractError
    from .skill_resources import (
        markdown_problems, published_tree, selection_problems, tree_paths, validate_plain_tree,
    )
else:
    from asset_formats import ContractError
    from skill_resources import (
        markdown_problems, published_tree, selection_problems, tree_paths, validate_plain_tree,
    )


LOGO = "docs/images/assay-mark.svg"
RESOURCE_DIRS = {"assets", "examples", "references", "scripts", "templates"}
HOOK_FILES = {
    "skills/route-subagents/scripts/routing_hook.py",
    "skills/route-subagents/scripts/skill_reminder.py",
    "skills/route-subagents/scripts/requirements-reminder.txt",
}


def codex_interface(developer: str, category: str, homepage: str, *, portable: bool) -> dict[str, Any]:
    description = (
        "Assay helps developers check code changes against requirements. "
        "Find a case your tests miss, review a patch against the original issue, "
        "or turn primary sources into an implementation plan. "
        "Give the skill your requirements and the files or diff to inspect. "
    )
    if portable:
        description += "This edition includes skills only. It adds no hooks or agent profiles."
    else:
        description += "The GitHub plugin also includes hooks for skill reminders and delegation checks."
    return {
        "displayName": "Assay",
        "shortDescription": "Plan, test and review code",
        "longDescription": description,
        "developerName": developer,
        "category": category,
        "websiteURL": homepage,
        "supportURL": homepage + "/issues",
        "logo": "./" + LOGO,
        "composerIcon": "./" + LOGO,
        "defaultPrompt": [
            "Find a case these tests miss and show the smallest test that would catch it.",
            "Review this patch against the original issue and cite the code behind each finding.",
            "Compare the options using primary sources and propose a migration plan with acceptance tests.",
        ],
    }


def validate_listing(manifest: bytes, logo: bytes) -> None:
    """Enforce submission limits even when the portal would accept a draft."""
    data = json.loads(manifest)
    settings = data["extensions"]["com.openai"]
    if set(settings) != {"interface"} or {"hooks", "mcpServers", "apps", "skills"} & data.keys():
        raise ContractError("expected a skills-only portable manifest")
    interface = settings["interface"]
    for key, limit in (
        ("displayName", 30), ("shortDescription", 30), ("developerName", 80),
        ("longDescription", 4000), ("websiteURL", 1024), ("supportURL", 1024),
    ):
        value = interface.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ContractError(f"invalid {key}: expected 1 to {limit} characters")
    prompts = interface["defaultPrompt"]
    if (len(prompts) > 3 or len(set(prompts)) != len(prompts)
            or any(not prompt.strip() or len(prompt) > 128 or "@" in prompt for prompt in prompts)):
        raise ContractError("invalid defaultPrompt")
    if any(interface.get(key) != "./" + LOGO for key in ("logo", "composerIcon")):
        raise ContractError("both icons must point to the packaged logo")
    try:
        svg = ElementTree.fromstring(logo)
        width, height = (int(svg.attrib[key]) for key in ("width", "height"))
    except (ElementTree.ParseError, KeyError, ValueError) as error:
        raise ContractError("expected an SVG logo with numeric dimensions") from error
    if width != height or width < 48 or len(logo) > 5 * 1024 * 1024:
        raise ContractError("expected a square logo of at least 48 px and at most 5 MiB")


def package_files(root: Path, sources: list[Path], manifest: bytes) -> dict[str, bytes]:
    published = published_tree(root, tracked_only=True)
    if published is None and (root / ".git").exists():
        raise ContractError("cannot determine tracked files for packaging")
    files = {"plugin.json": manifest}
    for name in ("LICENSE", LOGO):
        path = root / name
        if published is not None and path not in published:
            raise ContractError(f"missing tracked file: {name}")
        validate_plain_tree(path)
        files[name] = path.read_bytes()
    validate_listing(manifest, files[LOGO])
    for source in sources:
        validate_plain_tree(source, published)
        if len("assay:" + source.name) > 64:
            raise ContractError(f"qualified skill name too long: {source.name}")
        for path in tree_paths(source, published=published):
            local = path.relative_to(source)
            if (local.as_posix() not in {"SKILL.md", "agents/openai.yaml"}
                    and local.parts[0] not in RESOURCE_DIRS):
                continue
            if any(part in {"evals", "hooks"} or part.startswith(".") for part in local.parts):
                continue
            name = path.relative_to(root).as_posix()
            if name not in HOOK_FILES and path.is_file():
                files[name] = path.read_bytes()
    return files


def write_package(root: Path, sources: list[Path], manifest: bytes, output: Path) -> None:
    files = package_files(root, sources, manifest)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in sorted(files.items()):
            # ZipInfo's fixed timestamp and explicit Unix mode avoid host-specific bytes.
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)

    # Validate exactly what the recipient gets. The source checkout also holds
    # maintainer files that can make a broken runtime link appear to work.
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        with zipfile.ZipFile(buffer) as archive:
            archive.extractall(directory)
        skills = Path(directory).resolve() / "skills"
        expected = {source.name for source in sources}
        if {path.parent.name for path in skills.glob("*/SKILL.md")} != expected:
            raise ContractError("packaged skills differ from the catalog")
        problems = selection_problems(skills, expected)
        for path in tree_paths(skills, "*.md"):
            problems.extend(markdown_problems(path, skills, require="runtime"))
        if problems:
            raise ContractError("\n".join(problems))
    with output.open("xb") as target:
        target.write(buffer.getbuffer())
