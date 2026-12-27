"""Independent compatibility checks for the minimal native projection plan."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import assay as aa
import tomllib

ROOT = Path(__file__).resolve().parents[1]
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


def assert_inventory(catalog: aa.Catalog) -> None:
    actual = {asset.id for asset in catalog.assets}
    if actual != EXPECTED_ASSETS:
        raise aa.ContractError(
            f"compatibility fixture: expected {sorted(EXPECTED_ASSETS)}, got {sorted(actual)}"
        )


def assert_native_plan(catalog: aa.Catalog) -> None:
    with tempfile.TemporaryDirectory(prefix="assay-compat-") as directory:
        home = Path(directory)
        entries = aa.native_plan(ROOT, home)
        skills = sorted(
            asset_id.removeprefix("skill/") for asset_id in EXPECTED_ASSETS
            if asset_id.startswith("skill/")
        )
        expected_targets = {
            home / client / "skills" / name
            for name in skills for client in (".agents", ".claude")
        } | {
            home / ".codex/agents/evidence-reviewer.toml",
            home / ".claude/agents/evidence-reviewer.md",
            home / ".codex/agents/official-docs-researcher.toml",
            home / ".claude/agents/official-docs-researcher.md",
        }
        targets = {entry.target for entry in entries}
        if targets != expected_targets or len(entries) != len(expected_targets):
            raise aa.ContractError(
                f"compatibility fixture: native targets drifted: {sorted(map(str, targets))}"
            )

        assets = {asset.id: asset for asset in catalog.assets}
        by_target = {entry.target: entry for entry in entries}
        for name in skills:
            asset_id = f"skill/{name}"
            if assets[asset_id].activation != "automatic":
                raise aa.ContractError(
                    f"compatibility fixture: {name} must allow automatic discovery"
                )
            native = home / ".agents/skills" / name
            for client, target, source in (
                ("codex", native, ROOT / "skills" / name),
                ("claude", home / ".claude/skills" / name, native),
            ):
                entry = by_target[target]
                if (entry.asset_id != asset_id or entry.client != client
                        or entry.source != source or entry.mode != "link"):
                    raise aa.ContractError(
                        f"compatibility fixture: {name} lost its native {client} link"
                    )

        evidence = next(
            asset for asset in catalog.assets if asset.id == "profile/evidence-reviewer"
        )
        source = (ROOT / evidence.path).read_bytes()
        codex = aa.render_profile(source, evidence, "codex").decode("utf-8", "strict")
        claude = aa.render_profile(source, evidence, "claude").decode("utf-8", "strict")
        codex_document = tomllib.loads(codex)
        # Codex keeps the parent's sandbox whatever an agent file asks for, so the
        # adapter must not request one and must say what its boundary rests on.
        if "sandbox_mode" in codex_document:
            raise aa.ContractError(
                "compatibility fixture: Codex reviewer requests a sandbox Codex ignores"
            )
        if "runs in the parent session's sandbox" not in codex_document.get(
                "developer_instructions", ""):
            raise aa.ContractError(
                "compatibility fixture: Codex reviewer does not name the parent's sandbox"
            )
        header, body = claude.split("\n---\n", 1)
        if "\ntools: Read, Grep, Glob\n" not in header + "\n":
            raise aa.ContractError(
                "compatibility fixture: Claude reviewer is not a bounded reader"
            )
        if "permissionMode:" in header:
            raise aa.ContractError(
                "compatibility fixture: Claude plugin reviewer relies on ignored permission mode"
            )
        if "Capabilities unavailable in this projection: read-only-oracle" not in body:
            raise aa.ContractError(
                "compatibility fixture: Claude reviewer hides its unavailable oracle"
            )
        if "You may run the caller's declared read-only oracle" in body:
            raise aa.ContractError(
                "compatibility fixture: Claude reviewer is told to run an oracle it lacks"
            )
        if ("You may run the caller's declared read-only oracle" in codex
                or "Capabilities unavailable in this projection: read-only-oracle" not in codex):
            raise aa.ContractError(
                "compatibility fixture: Codex reviewer hides its unavailable shell oracle"
            )
        if any(codex_document.get("features", {}).get(feature) is not False
               for feature in ("shell_tool", "apps")):
            raise aa.ContractError("compatibility fixture: Codex reading profile enables execution")
        # A role file cannot turn off goals or delegation, so the adapter does not
        # pretend to and its instructions hold the ban.
        if ("goals" in codex_document.get("features", {}) or "agents" in codex_document
                or "do not spawn or delegate to another agent"
                not in codex_document.get("developer_instructions", "")):
            raise aa.ContractError(
                "compatibility fixture: Codex reading profile leaves its delegation ban to a setting Codex ignores"
            )
        profile = json.loads(source.decode("utf-8", "strict"))
        if "read-only-oracle" not in profile["capabilities"]:
            raise aa.ContractError(
                "compatibility fixture: reviewer oracle capability is absent"
            )


def main() -> int:
    try:
        problems = aa.check(ROOT)
        if problems:
            raise aa.ContractError("\n".join(problems))
        catalog = aa.load_catalog(ROOT)
        assert_inventory(catalog)
        assert_native_plan(catalog)
    except (aa.ContractError, OSError) as error:
        print(f"compatibility fixture: FAIL: {error}", file=sys.stderr)
        return 1
    print("compatibility fixture: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
