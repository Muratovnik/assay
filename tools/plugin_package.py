"""Build and check the plugin packages that client directories take from this collection."""

from __future__ import annotations

import io
import json
import re
import struct
import tempfile
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any
from xml.etree import ElementTree

if __package__:
    from .asset_formats import ContractError
    from .manifest_copy import git, new_directory, read_blobs, revision_manifest
    from .skill_resources import (
        PublishedTree, local_target, markdown_problems, markdown_targets, published_tree,
        selection_problems, tree_paths, validate_plain_tree,
    )
else:
    from asset_formats import ContractError
    from manifest_copy import git, new_directory, read_blobs, revision_manifest
    from skill_resources import (
        PublishedTree, local_target, markdown_problems, markdown_targets, published_tree,
        selection_problems, tree_paths, validate_plain_tree,
    )


MIB = 1024 * 1024
LOGO = "docs/images/assay-mark.svg"
# The Claude directory takes no SVG icon. This is LOGO rendered at 1024 by 1024.
ICON = "docs/images/assay-mark.png"
CLAUDE_ICON = ".claude-plugin/icon.png"
IMAGES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
RESOURCE_DIRS = {"assets", "examples", "references", "scripts", "templates"}
HOOK_FILES = {
    "skills/route-subagents/scripts/routing_hook.py",
    "skills/route-subagents/scripts/skill_reminder.py",
    "skills/route-subagents/scripts/requirements-reminder.txt",
}
# Nothing here runs for a user. Selection is by allowed name, so these are looked
# for in the finished package, where a test beside a runtime script would show.
TEST_DIRS = {"evals", "fixtures", "tests"}
TEST_FILE = re.compile(r"test_.*\.(?:mjs|py)|.*\.(?:spec|test)\.\w+")
MAINTAINER_FILES = {"AGENTS.md", "CLAUDE.md", "GEMINI.md"}
ARCHIVES = {".7z", ".gz", ".pyz", ".tar", ".tgz", ".whl", ".zip"}
PLUGIN_ROOT = "${CLAUDE_PLUGIN_ROOT}/"


@dataclass(frozen=True)
class Package:
    """What a finished package must hold and the limits its directory sets."""

    manifests: tuple[str, ...]
    required: tuple[str, ...]
    max_files: int | None = None
    max_bytes: int | None = None
    # Of a file that is not an image.
    max_text_bytes: int | None = None


OPENAI = Package(manifests=("plugin.json",), required=("LICENSE", LOGO))
# Limits: https://claude.com/docs/plugins/pre-submission-checklist, read 2026-12-24.
# A file of 5 MiB stops validation; over 512 files or 256 KiB waits for a reviewer.
CLAUDE = Package(
    manifests=(".claude-plugin/plugin.json",),
    # The hooks read VERSION and catalog.toml.
    required=("LICENSE", "README.md", "VERSION", "catalog.toml", "hooks/hooks.json", CLAUDE_ICON),
    max_files=512, max_bytes=5 * MIB, max_text_bytes=256 * 1024,
)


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


def source_file(root: Path, name: str, published: PublishedTree | None) -> bytes:
    path = root / name
    if published is not None and path not in published:
        raise ContractError(f"missing tracked file: {name}")
    if not path.is_file():
        raise ContractError(f"missing file: {name}")
    validate_plain_tree(path)
    return path.read_bytes()


def tracked_files(root: Path) -> PublishedTree | None:
    published = published_tree(root, tracked_only=True)
    if published is None and (root / ".git").exists():
        raise ContractError("cannot determine tracked files for packaging")
    return published


def skill_files(root: Path, sources: list[Path], published: PublishedTree | None) -> dict[str, bytes]:
    """The files of every skill that a client or an agent reads while it runs."""
    files = {}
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
            if path.is_file():
                files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def package_files(root: Path, sources: list[Path], manifest: bytes) -> dict[str, bytes]:
    """The skills-only package: no hooks, agent profiles or MCP servers."""
    published = tracked_files(root)
    files = {"plugin.json": manifest}
    for name in ("LICENSE", LOGO):
        files[name] = source_file(root, name, published)
    validate_listing(manifest, files[LOGO])
    skills = skill_files(root, sources, published)
    return files | {name: data for name, data in skills.items() if name not in HOOK_FILES}


def readme_files(root: Path, files: dict[str, bytes], repository: str, version: str,
                 published: PublishedTree | None) -> dict[str, bytes]:
    """README.md with its images, for a package that leaves other documents behind.

    A link to a file outside the package becomes a link to that file in the
    release. A link this misses is still relative, and the package check names it.
    """
    text = source_file(root, "README.md", published).decode("utf-8")
    result = {}
    for target in sorted(set(markdown_targets(text))):
        raw = local_target(target)
        if raw is None or (name := PurePosixPath(raw).as_posix()) in files:
            continue
        data = source_file(root, name, published)
        if PurePosixPath(name).suffix.lower() in IMAGES:
            result[name] = data
            continue
        text = re.sub(r'(\]\(|\bhref=")' + re.escape(target) + r'(?=[)"\s])',
                      lambda match: f"{match[1]}{repository}/blob/v{version}/{target}", text)
    return result | {"README.md": text.encode("utf-8")}


def claude_files(root: Path, sources: list[Path], version: str) -> dict[str, bytes]:
    """The whole plugin for Claude: skills, hooks and agent profiles."""
    published = tracked_files(root)
    files = {name: data for name, data in skill_files(root, sources, published).items()
             if not name.endswith("/agents/openai.yaml")}
    manifest = CLAUDE.manifests[0]
    for name in (manifest, "LICENSE", "VERSION", "catalog.toml"):
        files[name] = source_file(root, name, published)
    files[CLAUDE_ICON] = source_file(root, ICON, published)
    for directory in ("adapters/claude/agents", "hooks"):
        validate_plain_tree(root / directory, published)
        for path in tree_paths(root / directory, published=published):
            if path.is_file() and path != root / "hooks/codex.json":
                files[path.relative_to(root).as_posix()] = path.read_bytes()
    repository = json.loads(files[manifest])["repository"]
    return files | readme_files(root, files, repository, version, published)


def strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, (dict, list)):
        for item in value.values() if isinstance(value, dict) else value:
            yield from strings(item)


def manifest_problems(directory: Path, name: str, version: str) -> list[str]:
    """A manifest's version and every packaged path that it names."""
    try:
        data = json.loads((directory / name).read_bytes())
    except (OSError, ValueError) as error:
        return [f"{name}: {error}"]
    problems = []
    # A hook file carries no version of its own.
    if name != "hooks/hooks.json" and data.get("version") != version:
        problems.append(f"{name}: version {data.get('version')!r}, expected {version!r}")
    for value in strings(data):
        prefix = next((item for item in ("./", PLUGIN_ROOT) if value.startswith(item)), None)
        if prefix and not (directory / value.removeprefix(prefix)).exists():
            problems.append(f"{name}: missing resource {value!r}")
    return problems


def icon_problems(data: bytes) -> list[str]:
    # What `claude plugin validate` 2.1.354 asks for: a square PNG, 512 to 2048 px, under 2 MB.
    if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) >= 2_000_000:
        return [f"{CLAUDE_ICON}: expected a PNG under 2 MB"]
    width, height = struct.unpack(">II", data[16:24])
    if width != height or not 512 <= width <= 2048:
        return [f"{CLAUDE_ICON}: expected a square of 512 to 2048 px, found {width}x{height}"]
    return []


def package_problems(directory: Path, package: Package, skills: set[str], version: str) -> list[str]:
    """Check exactly what the recipient gets.

    The source checkout also holds maintainer files that can make a broken
    runtime link appear to work.
    """
    problems = []
    paths = {path.relative_to(directory).as_posix(): path
             for path in tree_paths(directory) if path.is_file()}
    problems.extend(f"{name}: missing" for name in package.required if name not in paths)
    for name in package.manifests + ("hooks/hooks.json",) * ("hooks/hooks.json" in paths):
        problems.extend(manifest_problems(directory, name, version))
    if CLAUDE_ICON in paths:
        problems.extend(icon_problems(paths[CLAUDE_ICON].read_bytes()))
    if package.max_files is not None and len(paths) > package.max_files:
        problems.append(f"{len(paths)} files, the directory allows {package.max_files}")
    for name, path in paths.items():
        pure, size = PurePosixPath(name), path.stat().st_size
        if TEST_DIRS & set(pure.parts[:-1]) or TEST_FILE.fullmatch(pure.name):
            problems.append(f"{name}: test material")
        if name in MAINTAINER_FILES or pure.suffix.lower() in ARCHIVES:
            problems.append(f"{name}: maintainer file or archive")
        limit = package.max_bytes if pure.suffix.lower() in IMAGES else package.max_text_bytes
        if limit is not None and size >= limit:
            problems.append(f"{name}: {size} bytes, the directory allows less than {limit}")
        if pure.suffix == ".md":
            problems.extend(markdown_problems(path, directory, require="runtime"))
    packaged = {PurePosixPath(name).parts[1] for name in paths
                if PurePosixPath(name).match("skills/*/SKILL.md")}
    if packaged != skills:
        problems.append("packaged skills differ from the catalog")
    else:
        problems.extend(selection_problems(directory / "skills", skills))
    return problems


def write_files(directory: Path, files: dict[str, bytes]) -> None:
    for name, data in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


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

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        with zipfile.ZipFile(buffer) as archive:
            archive.extractall(directory)
        problems = package_problems(Path(directory).resolve(), OPENAI, {source.name for source in sources},
                                    json.loads(manifest)["version"])
        if problems:
            raise ContractError("\n".join(problems))
    with output.open("xb") as target:
        target.write(buffer.getbuffer())


@contextmanager
def committed_tree(root: Path, scratch: Path) -> Iterator[tuple[str, Path]]:
    """The commit id of HEAD and a copy of its files, whatever this checkout holds.

    An edit that is not committed cannot reach a package, so it stops the build
    rather than being left out in silence.
    """
    if git(root, "status", "--porcelain", "--untracked-files=no").strip():
        raise ContractError("commit the changes to tracked files before building the packages")
    commit, entries = revision_manifest(root, "HEAD")
    blobs = read_blobs(root, {blob for _, blob in entries.values()})
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        source = Path(directory).resolve()
        write_files(source, {name: blobs[blob] for name, (_, blob) in entries.items()})
        yield commit, source


def write_catalogs(source: Path, sources: list[Path], version: str, output: Path) -> None:
    """Write each package that differs from the repository to a new directory."""
    with new_directory(output, source) as staging:
        claude = staging / "claude"
        write_files(claude, claude_files(source, sources, version))
        problems = package_problems(claude, CLAUDE, {item.name for item in sources}, version)
        if problems:
            raise ContractError("\n".join(problems))
