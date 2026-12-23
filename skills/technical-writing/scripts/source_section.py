"""Locate evidence lines under GitHub-style Markdown headings.

Pass --check DRAFT to pair each local Markdown section link to SOURCE with
one evidence line in reading order. Only the two named files are read.
A matching link that depends on the order of same-named headings gets a note.
Exit 0 for matches, 1 for wrong or missing links and 2 for unusable inputs.
This checks section membership, not the interpretation of the evidence.
"""
from __future__ import annotations

import argparse
from html import unescape
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit


def anchor_base(title: str) -> str:
    """Return the GitHub-style anchor of a title before any repeat number."""
    base = "".join(character for character in title.lower()
                   if character in " -_" or unicodedata.category(character)[0] in "LN")
    return base.replace(" ", "-")


def heading_entries(tokens: list) -> list[tuple[int, str, str, int]]:
    """Return level, title, GitHub-style anchor and opening token index."""
    used: set[str] = set()
    counts: dict[str, int] = {}
    result = []
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        title = "".join(child.content for child in tokens[index + 1].children or []
                        if child.type in {"text", "code_inline"}).strip()
        base = anchor = anchor_base(title)
        while anchor in used:
            counts[base] = counts.get(base, 0) + 1
            anchor = f"{base}-{counts[base]}"
        used.add(anchor)
        result.append((int(token.tag[1:]), title, anchor, index))
    return result


def section_aliases(tokens: list, entries: list) -> dict[str, int]:
    """Recognize a standalone empty HTML anchor just before its heading."""
    aliases = {}
    seen = {anchor for _, _, anchor, _ in entries}
    for _, _, _, index in entries:
        if index < 3 or tokens[index - 1].type != "paragraph_close":
            continue
        inline = tokens[index - 2]
        if inline.type != "inline" or not inline.children or inline.children[0].type != "html_inline":
            continue
        match = re.fullmatch(r"""<a\s+(?:name|id)=(["'])([^"'<>]+)\1></a>""", inline.content, re.I)
        if match:
            name = unescape(match[2])
            if name in seen:
                aliases.pop(name, None)
            else:
                aliases[name] = index
                seen.add(name)
    return aliases


def ordered_anchors(entries: list) -> set[str]:
    """Return the anchors that another heading of the same name above them would move.

    The first of several counts too: a new section above it takes the bare anchor.
    """
    bases = [anchor_base(title) for _, title, _, _ in entries]
    return {anchor for (_, _, anchor, _), base in zip(entries, bases)
            if anchor != base or bases.count(base) > 1}


def read_markdown(path: Path):
    from markdown_it import MarkdownIt

    text = path.read_text(encoding="utf-8-sig")
    # Keep the original line numbers when skipping YAML front matter.
    meta = re.match(r"\A---\n.*?\n---(?:\n|\Z)", text, re.DOTALL)
    body = "\n" * meta[0].count("\n") + text[meta.end():] if meta else text
    return text.split("\n"), MarkdownIt("commonmark").parse(body)


def section_links(draft: Path, source: Path):
    _, tokens = read_markdown(draft)
    for token in tokens:
        if token.type != "inline":
            continue
        for child in token.children or []:
            if child.type != "link_open":
                continue
            url = urlsplit(child.attrGet("href"))
            if not url.fragment or url.scheme or url.netloc:
                continue
            raw = unquote(url.path)
            if raw.startswith(("/", "\\")) or "\\" in raw or Path(raw).drive:
                continue
            target = draft.parent / raw if raw else draft
            if target.resolve() == source.resolve():
                yield unquote(url.fragment)


def inspect(source: Path, numbers: list[int], draft: Path | None) -> int:
    lines, tokens = read_markdown(source)
    entries = heading_entries(tokens)
    targets = {anchor: index for _, _, anchor, index in entries if anchor}
    aliases = section_aliases(tokens, entries)
    targets.update(aliases)
    ordered = ordered_anchors(entries) - set(aliases)
    names: dict[int, list[str]] = {}
    for anchor, index in targets.items():
        names.setdefault(index, []).append(f"#{anchor}")
    links = list(section_links(draft, source)) if draft else []
    if draft and len(links) != len(numbers):
        print(f"Found {len(links)} section links to {source} for {len(numbers)} evidence lines. "
              "Supply one line per link in order.", file=sys.stderr)
        return 2 if links else 1
    success = True
    for pos, number in enumerate(numbers):
        if not 1 <= number <= len(lines) or not lines[number - 1].strip():
            raise ValueError(f"No evidence at line {number}")
        trail = {}
        for level, title, _, index in entries:
            start = tokens[index].map[0] + 1
            if start > number:
                break
            trail = {k: v for k, v in trail.items() if k < level}
            trail[level] = (index, start, title)
        trail_indexes = [index for index, _, _ in trail.values()]
        path = set(trail_indexes)
        if not path.intersection(names):
            raise ValueError(f"No addressable heading for line {number}")
        print(f"{source}:{number}  {lines[number - 1].strip()}")
        for index, start, title in trail.values():
            print(f"  {start}  {title}  {' '.join(names.get(index, []))}")
        if draft:
            actual = links[pos]
            match = targets.get(actual) in path
            print(f"  Link {pos + 1} #{actual}  {'contains line' if match else 'MISSES line'}")
            if not match and actual in targets:
                print(f"  Linked heading at line {tokens[targets[actual]].map[0] + 1}")
            if match and actual in ordered:
                print(f"  #{actual} is numbered by order: a new section of that name above it moves the link.")
                # The closest heading at or above the linked one whose address has no such order.
                fixed = [f"#{anchor}" for index in reversed(trail_indexes) if index <= targets[actual]
                         for anchor, owner in targets.items() if owner == index and anchor not in ordered]
                if fixed:
                    print(f"  If {source.name} can still grow, {fixed[0]} keeps its place.")
            success &= match
    print("Check the wording, scope and later corrections against the source.")
    return 0 if success else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("lines", type=int, nargs="+")
    parser.add_argument("--check", type=Path, metavar="DRAFT")
    args = parser.parse_args()
    try:
        return inspect(args.source, args.lines, args.check)
    except ImportError:
        print("Needs markdown-it-py. Check the source and links manually.", file=sys.stderr)
    except (OSError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
    return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
