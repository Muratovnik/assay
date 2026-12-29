"""Independent expectations for native links and rendered profiles."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
from runtime.acceptance import Status, compare_links


EXPECTED_ASSETS = {
    "profile/evidence-reviewer",
    "profile/official-docs-researcher",
    "skill/independent-audit",
    "skill/ui-delivery",
    "skill/product-flow-mapping",
    "skill/route-subagents",
    "skill/skill-evaluation",
    "skill/evidence-research",
    "skill/audience-research",
    "skill/content-strategy",
    "skill/distribution-planning",
    "skill/community-engagement",
    "skill/product-adoption",
    "skill/impact-analysis",
    "skill/test-writing",
    "skill/test-audit",
    "skill/code-change",
    "skill/implementation-planning",
    "skill/software-architecture",
    "skill/research-driven-change",
    "skill/technical-writing",
    "skill/text-writing",
    "skill/retrospective",
    "skill/critical-discussion",
    "skill/instruction-maintenance",
}


def expected_links(root: Path, home: Path):
    for asset in sorted(EXPECTED_ASSETS):
        kind, name = asset.split("/")
        if kind == "skill":
            native = home / ".agents/skills" / name
            yield asset, "codex", str(native), str(root / "skills" / name), "link"
            yield asset, "claude", str(home / ".claude/skills" / name), str(native), "link"
        else:
            source = str(root / "profiles" / f"{name}.json")
            yield asset, "codex", str(home / ".codex/agents" / f"{name}.toml"), source, "render"
            yield asset, "claude", str(home / ".claude/agents" / f"{name}.md"), source, "render"


def compare_plan(root: Path, home: Path, rows: list):
    if not isinstance(rows, list) or not all(isinstance(row, (tuple, list)) for row in rows):
        return Status.UNKNOWN, "invalid native plan"
    result = compare_links(expected=expected_links(root, home), observed=map(tuple, rows))
    if result.status == Status.UNKNOWN:
        return result.status, "invalid native plan"
    if result.status == Status.MISMATCH:
        return result.status, f"native plan: missing {result.missing}, extra {result.extra}"
    return result.status, "native plan matched"
