"""Claude transcript controls built from the files that ship in this checkout."""
from __future__ import annotations

import json
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def material(skill, relative="SKILL.md"):
    return (SKILLS / skill.removeprefix("assay:") / relative).read_text(encoding="utf-8")


def delivery(skill, *, ident="s1", output=None, error=False, via_read=False, **extra):
    tool, data = "Skill", {"skill": "assay:" + skill}
    if via_read:
        tool, data = "Read", {"file_path": str(SKILLS / skill / "SKILL.md")}
    return [{"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": tool, "id": ident, "input": data}]}, **extra},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": ident, "is_error": error,
                 "content": material(skill) if output is None else output}]}, **extra}]


def failed_read(path, skill):
    entries = delivery(skill, output="File not found", error=True, via_read=True)
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")
    return str(path)
