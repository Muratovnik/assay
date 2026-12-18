"""Validate Markdown references in source and copied skill selections.

CommonMark parsing belongs to markdown-it-py. This module owns only Assay's
resource-boundary policy, not an installer, dependency resolver or renderer.
Section links are checked against GitHub-style heading anchors.
"""
from __future__ import annotations

import os
import runpy
import shutil
import stat
import subprocess
import tempfile
from collections.abc import Iterable
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import Literal
from urllib.parse import unquote, urlsplit

if __package__:
    from .asset_formats import ContractError, FRONTMATTER, frontmatter
else:
    from asset_formats import ContractError, FRONTMATTER, frontmatter

OPTIONAL_SKILLS = "assay-optional-skills"
# Directories a tool writes wherever it runs: a bytecode cache beside each
# imported module, Git metadata in each nested checkout. None is source at any
# depth. The rule compares names rather than asking Git, so it holds the same
# in the release tool's Git-free snapshot.
GENERATED_DEFAULTS = frozenset({".git", "__pycache__"})


class PublishedTree:
    """The files Git would publish from a checkout: tracked or not ignored.

    In a checkout the gates read this set rather than the disk, so an ignored
    file anywhere in the tree (a tool cache, an editor backup, a local draft)
    is no input to them, whatever its bytes. A tree without Git, such as the
    release tool's snapshot, holds no ignored files and is walked on disk.
    """

    def __init__(self, root: Path, files: Iterable[str]) -> None:
        self.root = root
        self.files = frozenset(files)
        self.directories = frozenset(
            parent.as_posix()
            for name in self.files
            for parent in PurePosixPath(name).parents
        )

    def __contains__(self, path: object) -> bool:
        """Whether path is a published file or a directory that holds one."""
        if not isinstance(path, Path):
            return False
        try:
            relative = path.relative_to(self.root).as_posix()
        except ValueError:
            return False
        return relative in self.files or relative in self.directories


def published_tree(root: Path, *, tracked_only: bool = False) -> PublishedTree | None:
    """The published file set of the checkout whose top level is root, or None.

    Git answers for whichever repository contains a directory, and a tree that
    an outer checkout ignores would list no files at all. Only a root that is
    itself a work tree's top level takes its file set from Git; every other
    tree, and any run where Git is missing or fails, is walked on disk.
    A distribution archive requests tracked files only so that local drafts
    do not ship. Its caller must reject an unavailable index in a checkout.
    """
    git = shutil.which("git")
    if git is None:
        return None
    try:
        top = subprocess.run([git, "-C", str(root), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=False)
        if top.returncode or not os.path.samefile(top.stdout.strip(), root):
            return None
        args = [git, "-C", str(root), "ls-files", "-z", "--cached"]
        if not tracked_only:
            args.extend(["--others", "--exclude-standard"])
        listing = subprocess.run(
            args,
            capture_output=True, check=True,
        )
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None
    # An untracked nested repository is listed as its directory, with a
    # trailing slash; Git publishes none of its files.
    names = listing.stdout.decode("utf-8", "surrogateescape").split("\0")
    return PublishedTree(root, (name for name in names if name and not name.endswith("/")))


def tree_paths(directory: Path, pattern: str = "*",
               published: PublishedTree | None = None) -> list[Path]:
    """Sorted paths below directory matching pattern that are source.

    Generated directories are never source; with a published set, neither is
    anything Git would not publish.
    """
    return sorted(
        path for path in directory.rglob(pattern)
        if GENERATED_DEFAULTS.isdisjoint(path.relative_to(directory).parts)
        and (published is None or path in published)
    )


class _HTMLReferences(HTMLParser):
    def __init__(self, *, links_only: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.links_only = links_only
        self.targets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        wanted = {"a": "href", "img": "src"}.get(tag)
        if wanted and (not self.links_only or tag == "a"):
            self.targets.extend(
                value for key, value in attrs if key == wanted and value is not None
            )


def _markdown_parser():
    try:
        from markdown_it import MarkdownIt
    except ImportError as error:
        raise ContractError(
            "Markdown validation requires markdown-it-py; install "
            "requirements-tools.txt in your tooling environment"
        ) from error
    return MarkdownIt("commonmark")


def _parse(text: str) -> list:
    match = FRONTMATTER.match(text)
    if match:
        text = text[match.end():]
    return _markdown_parser().parse(text)


def embedded_table_headers(text: str, row_prefixes: tuple[str, ...]) -> list[int]:
    """Locate second headers swallowed as body rows in tables of interest."""
    lines = text.split("\n")
    candidates = {
        i for i, line in enumerate(lines)
        if i and "|" in lines[i - 1] and "-" in line and not line.strip(" \t|:-")
    }
    if len(candidates) < 2:
        return []

    parser = _markdown_parser().enable("table").disable("inline")
    headers = []
    for token in parser.parse(text):
        if token.type != "table_open":
            continue
        start, end = token.map
        if not any(line.startswith(row_prefixes) for line in lines[start + 2:end]):
            continue
        for i in range(start + 3, end):
            if i not in candidates:
                continue
            # Reparse the pair alone to recover columns truncated by the outer table.
            pair = parser.parse(lines[i - 1] + "\n" + lines[i])
            if pair and pair[0].type == "table_open":
                headers.append(i)
    return headers


# Use the same heading rules in the standalone skill and the project gate.
_section_script = Path(__file__).resolve().parents[1] / "skills/technical-writing/scripts/source_section.py"
_sections = runpy.run_path(str(_section_script))


def headings(text: str) -> list[tuple[int, str, str, int]]:
    """Return level, title, GitHub-style anchor and token index for each heading."""
    return _sections["heading_entries"](_parse(text))


def heading_anchors(text: str) -> set[str]:
    """Return heading anchors and explicit aliases immediately before headings."""
    tokens = _parse(text)
    entries = _sections["heading_entries"](tokens)
    return {anchor for _, _, anchor, _ in entries} | set(_sections["section_aliases"](tokens, entries))


def markdown_targets(text: str) -> list[str]:
    """Extract real links, excluding examples inside code spans and fences."""
    return _targets(_parse(text))


def _targets(tokens: list, *, links_only: bool = False) -> list[str]:
    result: list[str] = []
    pending = list(tokens)
    while pending:
        token = pending.pop()
        if links_only and token.type == "image":
            continue
        attribute = {"link_open": "href", "image": "src"}.get(token.type)
        if attribute:
            target = token.attrGet(attribute)
            if target is not None:
                result.append(target)
        elif token.type in {"html_inline", "html_block"}:
            parser = _HTMLReferences(links_only=links_only)
            parser.feed(token.content)
            parser.close()
            result.extend(parser.targets)
        pending.extend(token.children or [])
    return result


def local_target(target: str) -> str | None:
    parsed = urlsplit(target)
    if parsed.scheme in {"http", "https", "mailto"} or (
        parsed.netloc and not parsed.scheme
    ):
        return None
    if parsed.scheme:
        raise ValueError(f"unsupported resource scheme {parsed.scheme!r}")
    raw = unquote(parsed.path)
    if "\\" in raw or "\x00" in raw or PurePosixPath(raw).is_absolute():
        raise ValueError("resource paths must be relative POSIX paths without NUL")
    return raw or None


def linked_files(path: Path) -> set[Path]:
    """Local destinations a reader can follow, excluding embedded resources."""
    links = _targets(_parse(path.read_text(encoding="utf-8")), links_only=True)
    return {(path.parent / raw).resolve() for target in links
            if (raw := local_target(target)) is not None}


def markdown_problems(path: Path, root: Path,
                      published: PublishedTree | None = None, *,
                      require: Literal["resource", "file", "runtime"] = "resource") -> list[str]:
    problems: list[str] = []
    label = path.relative_to(root).as_posix()
    try:
        targets = markdown_targets(path.read_text(encoding="utf-8", errors="strict"))
    except (OSError, UnicodeError, ContractError) as error:
        return [f"{label}: {error}"]
    anchors: dict[Path, set[str]] = {}
    for target in targets:
        try:
            raw = local_target(target)
            parsed = urlsplit(target)
            if raw is not None:
                resolved = (path.parent / raw).resolve(strict=True)
                relative = resolved.relative_to(root.resolve(strict=True))
                if require == "runtime" and ("evals" in relative.parts or not resolved.is_file()):
                    problems.append(f"{label}: not a runtime file {target!r}")
                    continue
                if require == "file" and not resolved.is_file():
                    problems.append(f"{label}: not a file {target!r}")
                    continue
                if published is not None and root / relative not in published:
                    raise ValueError("unpublished link target")
            elif parsed.fragment and not parsed.scheme and not parsed.netloc:
                resolved = path.resolve(strict=True)
            else:
                continue
        except (OSError, RuntimeError, ValueError):
            # Path.resolve reports symlink loops as RuntimeError on Python 3.11–3.12.
            problems.append(f"{label}: broken or out-of-root link {target!r}")
            continue
        fragment = unquote(parsed.fragment)
        if not fragment or resolved.suffix != ".md" or not resolved.is_file():
            continue
        try:
            if resolved not in anchors:
                anchors[resolved] = heading_anchors(resolved.read_text(encoding="utf-8", errors="strict"))
        except (OSError, UnicodeError, ContractError) as error:
            problems.append(f"{label}: unreadable link target {target!r}: {error}")
            continue
        if fragment not in anchors[resolved]:
            problems.append(f"{label}: link to a missing section {target!r}")
    return problems


REACHABLE_DIRECTORIES = ("references", "examples")
UNREAD_DIRECTORIES = ("evals",)


def unreachable_problems(skill: Path, root: Path,
                         published: PublishedTree | None = None) -> list[str]:
    """Name each file under references/ or examples/ that SKILL.md does not link.

    The link must be in SKILL.md itself. A file reached only through another
    reference counts as unlinked: an agent may preview a nested file partially
    instead of reading it, so Anthropic's skill guidance keeps references one
    level deep. References may still link each other. Links that leave the
    skill, break or point into evals/ reach nothing here; markdown_problems
    reports the broken ones.
    """
    definition = skill / "SKILL.md"
    if not definition.is_file():
        return []
    base = skill.resolve(strict=True)
    reached: set[Path] = set()
    try:
        tokens = _parse(definition.read_text(encoding="utf-8", errors="strict"))
    except (OSError, UnicodeError, ContractError):
        tokens = []
    links = set(_targets(tokens, links_only=True))
    for target in _targets(tokens):
        try:
            raw = local_target(target)
            if raw is None:
                continue
            resolved = (definition.parent / raw).resolve(strict=True)
            relative = resolved.relative_to(base)
        except (OSError, RuntimeError, ValueError):
            continue
        # A diagram can be embedded. A Markdown procedure needs a navigable link.
        if resolved.suffix.lower() == ".md" and target not in links:
            continue
        if resolved.is_file() and relative.parts[0] not in UNREAD_DIRECTORIES:
            reached.add(resolved)
    label = skill.relative_to(root).as_posix()
    return [
        f"{label}/{path.relative_to(skill).as_posix()}: not linked from "
        f"{label}/SKILL.md; link it there with the condition for reading it, "
        "or move or delete it"
        for directory in REACHABLE_DIRECTORIES
        for path in tree_paths(skill / directory, published=published)
        if path.is_file() and path.resolve(strict=True) not in reached
    ]


CONTENTS_THRESHOLD = 100
CONTENTS_TITLE = "Contents"


def contents_problems(skill: Path, root: Path,
                      published: PublishedTree | None = None) -> list[str]:
    """Name each long Markdown file under references/ or examples/ without a contents list.

    A file over CONTENTS_THRESHOLD lines opens its section list with a
    `## Contents` heading as its first second-level heading, starting within
    the first CONTENTS_THRESHOLD lines, whose links cover every other
    second-level heading. A partial preview then still shows the whole scope,
    and markdown_problems turns a renamed heading into a broken link instead of
    a stale entry.
    """
    problems: list[str] = []
    for directory in REACHABLE_DIRECTORIES:
        for path in tree_paths(skill / directory, "*.md", published):
            label = path.relative_to(root).as_posix()
            try:
                text = path.read_text(encoding="utf-8", errors="strict")
                if len(text.splitlines()) <= CONTENTS_THRESHOLD:
                    continue
                tokens = _parse(text)
                sections = [entry for entry in headings(text) if entry[0] == 2]
            except (OSError, UnicodeError, ContractError) as error:
                problems.append(f"{label}: {error}")
                continue
            # _parse drops frontmatter, so token line numbers start after it.
            match = FRONTMATTER.match(text)
            offset = text.count("\n", 0, match.end()) if match else 0
            if not sections or sections[0][1] != CONTENTS_TITLE:
                problems.append(
                    f"{label}: over {CONTENTS_THRESHOLD} lines; open its sections with "
                    f"a '## {CONTENTS_TITLE}' list as the first second-level heading"
                )
                continue
            _, _, _, start = sections[0]
            if offset + tokens[start].map[0] >= CONTENTS_THRESHOLD:
                problems.append(
                    f"{label}: '## {CONTENTS_TITLE}' must start within the first "
                    f"{CONTENTS_THRESHOLD} lines"
                )
            end = next(
                (index for index in range(start + 1, len(tokens))
                 if tokens[index].type == "heading_open"),
                len(tokens),
            )
            linked: set[str] = set()
            for target in _targets(tokens[start + 1:end], links_only=True):
                try:
                    parsed = urlsplit(target)
                    if parsed.scheme or parsed.netloc or not parsed.fragment:
                        continue
                    raw = local_target(target)
                    if raw and (path.parent / raw).resolve(strict=True) != path.resolve(strict=True):
                        continue
                except (OSError, RuntimeError, ValueError):
                    # Broken links are diagnosed by markdown_problems.
                    continue
                linked.add(unquote(parsed.fragment))
            missing = [anchor for _, _, anchor, _ in sections[1:] if anchor not in linked]
            if missing:
                problems.append(
                    f"{label}: '## {CONTENTS_TITLE}' does not link "
                    + ", ".join(f"#{anchor}" for anchor in missing)
                )
    return problems


def validate_plain_tree(path: Path, published: PublishedTree | None = None) -> None:
    """Refuse links, reparse points and special files before reading/copying.

    With a published set, what Git would not publish is neither inspected nor
    descended into: it is not part of the source being read or copied.
    """
    def inspect(item: Path) -> None:
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        ):
            raise ContractError(f"linked resource is unsupported: {item.name}")
        if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise ContractError(f"non-regular resource is unsupported: {item.name}")

    inspect(path)
    for current, directories, files in os.walk(path, followlinks=False):
        if published is not None:
            directories[:] = [name for name in directories if Path(current) / name in published]
            files = [name for name in files if Path(current) / name in published]
        for name in directories + files:
            inspect(Path(current) / name)


def selection_problems(skills_root: Path, known: set[str]) -> list[str]:
    """Check a copied layout; absence is allowed only for declared peers.

    This checks Markdown targets, not script imports, dynamic paths, fallback
    quality, client discovery or agent behavior.
    """
    problems: list[str] = []
    try:
        validate_plain_tree(skills_root)
        boundary = skills_root.resolve(strict=True)
        skills = sorted(path for path in skills_root.iterdir() if path.is_dir())
        if not skills or any(skill.name not in known for skill in skills):
            raise ContractError("selection must contain known skills")
    except (OSError, ContractError) as error:
        return [str(error)]
    for skill in skills:
        try:
            metadata = frontmatter(skill / "SKILL.md").get("metadata", {})
            if not isinstance(metadata, dict):
                raise ContractError("metadata must be an object")
            declared = metadata.get(OPTIONAL_SKILLS, "")
            if not isinstance(declared, str):
                raise ContractError(f"{OPTIONAL_SKILLS} must be a string")
            optional = declared.split()
            if len(optional) != len(set(optional)) or set(optional) - (known - {skill.name}):
                raise ContractError(f"{OPTIONAL_SKILLS} contains duplicate, unknown or self dependencies")
            used: set[str] = set()
            for path in tree_paths(skill, "*.md"):
                if "evals" in path.relative_to(skill).parts:
                    continue
                for target in markdown_targets(path.read_text(encoding="utf-8", errors="strict")):
                    try:
                        raw = local_target(target)
                        if raw is None:
                            continue
                        resolved = (path.parent / raw).resolve(strict=False)
                        relative = resolved.relative_to(boundary)
                        peer = relative.parts[0] if relative.parts else ""
                        if peer != skill.name:
                            if peer not in optional:
                                raise ValueError("undeclared cross-skill resource")
                            used.add(peer)
                            peer_root = skills_root / peer
                            if not peer_root.exists():
                                continue
                            if not peer_root.is_dir():
                                raise ValueError("present peer must be a skill directory")
                        if not resolved.exists():
                            raise ValueError("missing required resource")
                    except (OSError, ValueError) as error:
                        problems.append(
                            f"{path.relative_to(skills_root)}: unavailable packaged resource {target!r}: {error}"
                        )
            if set(optional) - used:
                problems.append(f"{skill.name}: unused optional declarations: {', '.join(sorted(set(optional) - used))}")
        except (ContractError, OSError, UnicodeError) as error:
            problems.append(f"{skill.name}: {error}")
    return problems


def distribution_problems(sources: list[Path],
                          published: PublishedTree | None = None) -> list[str]:
    """Check the collection and every singleton copy without installing it.

    With a published set, the copies hold only what Git would publish.
    """
    known = {source.name for source in sources}
    if not sources or len(known) != len(sources):
        return ["distribution: expected distinct, non-empty skill sources"]
    try:
        for source in sources:
            validate_plain_tree(source, published)

        def unpublished(directory: str, names: list[str]) -> list[str]:
            if published is None:
                return []
            return [name for name in names if Path(directory) / name not in published]

        problems: list[str] = []
        for selected in [sources] + [[source] for source in sources]:
            with tempfile.TemporaryDirectory(prefix="assay-skill-copy-") as directory:
                copied = Path(directory) / "skills"
                copied.mkdir()
                for source in selected:
                    shutil.copytree(source, copied / source.name, symlinks=True, ignore=unpublished)
                label = "collection" if len(selected) > 1 else selected[0].name
                problems.extend(
                    f"distribution ({label}): {problem}"
                    for problem in selection_problems(copied, known)
                )
        return sorted(set(problems))
    except (OSError, ValueError, ContractError) as error:
        return [f"distribution: {error}"]
