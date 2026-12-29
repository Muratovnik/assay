"""Independent compatibility checks for the minimal native projection plan."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import tomllib

import assay as aa
from native_links import EXPECTED_ASSETS, Status, compare_plan

ROOT = Path(__file__).resolve().parents[1]


def assert_inventory(catalog: aa.Catalog) -> None:
    actual = {asset.id for asset in catalog.assets}
    if actual != EXPECTED_ASSETS:
        raise aa.ContractError(
            f"compatibility fixture: expected {sorted(EXPECTED_ASSETS)}, got {sorted(actual)}"
        )


def native_rows(home: Path) -> list:
    return [(e.asset_id, e.client, str(e.target), str(e.source), e.mode)
            for e in aa.native_plan(ROOT, home)]


def assert_native_plan(catalog: aa.Catalog) -> None:
    with tempfile.TemporaryDirectory(prefix="assay-compat-") as directory:
        home = Path(directory)
        status, message = compare_plan(ROOT, home, native_rows(home))
        if status != Status.CONFIRMED:
            raise aa.ContractError(message)
    assert_discovery(catalog)


def assert_discovery(catalog: aa.Catalog) -> None:
    for asset in catalog.assets:
        if asset.id.startswith("skill/") and asset.activation != "automatic":
            raise aa.ContractError(f"{asset.id} must allow automatic discovery")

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
        if sys.argv[1:2] == ["--plan"]:
            assert_discovery(catalog)
            print(json.dumps(native_rows(Path(sys.argv[2]))))
            return 0
        assert_native_plan(catalog)
    except (aa.ContractError, OSError) as error:
        print(f"compatibility fixture: FAIL: {error}", file=sys.stderr)
        return 1
    print("compatibility fixture: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
