from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools import assay, plugin_package
from tools.test_assay import write_fixture


class DirectoryPackageTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        write_fixture(self.root)
        self.skill = self.root / "skills/route-subagents"
        self.logo = self.root / "docs/images/assay-mark.svg"
        self.logo.parent.mkdir(parents=True)
        self.logo.write_text('<svg width="48" height="48"/>\n', encoding="utf-8")
        self.manifest = assay.codex_plugin("1.0.0", portable=True)
        self.output = self.root / "dist/assay.zip"

    def build(self) -> None:
        plugin_package.write_package(self.root, [self.skill], self.manifest, self.output)

    def test_archive_has_one_root_and_only_runtime_resources(self) -> None:
        resources = [
            "references/guide.md", "examples/demo.md", "templates/plan.md",
            "scripts/helper.py", "assets/browser/check.mjs",
        ]
        excluded = [
            "scripts/routing_hook.py", "scripts/skill_reminder.py",
            "scripts/requirements-reminder.txt", "scripts/__pycache__/helper.pyc",
            "evals/grading.md", "hooks/hooks.json", "assets/.draft",
        ]
        for path in ([self.skill / name for name in resources + excluded]
                     + [self.root / name for name in (
                         "hooks/codex.json", "hooks/hooks.json", "mcp.json",
                         ".codex-plugin/plugin.json", ".claude-plugin/plugin.json",
                     )]):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture\n")
        self.build()
        with zipfile.ZipFile(self.output) as archive:
            expected = ["plugin.json", "LICENSE", "docs/images/assay-mark.svg"] + [
                f"skills/route-subagents/{name}"
                for name in ["SKILL.md", "agents/openai.yaml", *resources]
            ]
            self.assertEqual(sorted(expected), archive.namelist())
            for name in expected:
                if name != "plugin.json":
                    self.assertEqual((self.root / name).read_bytes(), archive.read(name))
            package = json.loads(archive.read("plugin.json"))
            self.assertEqual("1.0.0", package["version"])
            self.assertNotIn("hooks", package)
            self.assertEqual({"interface"}, set(package["extensions"]["com.openai"]))
            interface = package["extensions"]["com.openai"]["interface"]
            full = json.loads(assay.codex_plugin("1.0.0"))
            self.assertEqual("./hooks/codex.json", full["hooks"])
            self.assertEqual("./skills/", full["skills"])
            for key in ("logo", "composerIcon"):
                self.assertEqual("./docs/images/assay-mark.svg", interface[key])
                self.assertEqual(interface[key], full["interface"][key])

    def test_repeatable_and_refuses_to_replace_an_existing_archive(self) -> None:
        self.build()
        first = self.output.read_bytes()
        with self.assertRaises(FileExistsError):
            self.build()
        self.assertEqual(first, self.output.read_bytes())
        self.output = self.root / "second.zip"
        self.build()
        self.assertEqual(first, self.output.read_bytes())

    def test_a_local_draft_cannot_leak_into_a_checkout_build(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True, capture_output=True)
        (self.skill / "references").mkdir()
        (self.skill / "references/draft.md").write_bytes(b"local only\n")
        self.build()
        with zipfile.ZipFile(self.output) as archive:
            self.assertNotIn("skills/route-subagents/references/draft.md", archive.namelist())

    def test_a_source_link_to_an_omitted_file_fails_before_writing(self) -> None:
        (self.skill / "notes.md").write_bytes(b"local\n")
        with (self.skill / "SKILL.md").open("ab") as entry:
            entry.write(b"[notes](notes.md)\n")
        with self.assertRaisesRegex(assay.ContractError, "notes.md"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_rejects_hook_registration_in_either_manifest_location(self) -> None:
        for nested in (True, False):
            data = json.loads(self.manifest)
            settings = data["extensions"]["com.openai"] if nested else data
            settings["hooks"] = "./hooks/codex.json"
            with self.subTest(nested=nested), self.assertRaisesRegex(assay.ContractError, "skills-only"):
                plugin_package.validate_listing(assay.json_document(data), self.logo.read_bytes())

    def test_submission_limits_apply_even_to_valid_draft_metadata(self) -> None:
        for key, value in (
            ("shortDescription", "x" * 31), ("displayName", "x" * 31),
            ("longDescription", "x" * 4001), ("developerName", "x" * 81),
            ("defaultPrompt", ["x" * 129]), ("defaultPrompt", ["one", "one"]),
            ("defaultPrompt", ["a", "b", "c", "d"]), ("logo", "./missing.svg"),
        ):
            data = json.loads(self.manifest)
            data["extensions"]["com.openai"]["interface"][key] = value
            with self.subTest(key=key, value=str(value)[:15]), self.assertRaises(assay.ContractError):
                plugin_package.validate_listing(assay.json_document(data), self.logo.read_bytes())
        self.logo.write_bytes(b'<svg width="512" height="64"/>')
        with self.assertRaisesRegex(assay.ContractError, "square"):
            self.build()
