from __future__ import annotations

import contextlib
import io
import json
import struct
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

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


class CatalogTests(unittest.TestCase):
    """The packages built from a commit, checked as the recipient gets them."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "source"
        self.output = self.root / "dist/catalogs"
        self.claude = self.output / "claude"
        self.skill = self.root / "skills/route-subagents"
        write_fixture(self.root)
        assay.write_rendered(self.root)
        self.write("docs/images/assay-mark.svg", b'<svg width="512" height="512"/>\n')
        self.write("docs/images/assay-mark.png", self.png(1024, 1024))
        self.write("docs/guide.md", b"# Guide\n\n## Setup\n")
        self.write("docs/skills-privacy.md", b"# Privacy policy\n\nData use.\n")
        self.write("hooks/runtime/cli.py", b"# entry point\n")
        self.write("skills/route-subagents/evals/cases.json", b"{}\n")
        with (self.root / "README.md").open("ab") as readme:
            readme.write(b'\n<img src="docs/images/assay-mark.svg" alt="">\n\n'
                         b"[Set up](docs/guide.md#setup) under the [license](LICENSE).\n")
        self.write(".gitignore", b"dist/\n")
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")

    @staticmethod
    def png(width: int, height: int) -> bytes:
        return b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", width, height)

    def write(self, name: str, data: bytes) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *arguments],
                              cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--no-verify", "-m", "fixture")

    def build(self) -> None:
        errors = io.StringIO()
        arguments = ["--root", str(self.root), "package", "--catalogs", str(self.output)]
        with mock.patch.object(assay, "check", return_value=[]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
            if assay.main(arguments):
                raise assay.ContractError(errors.getvalue())

    @staticmethod
    def contents(directory: Path) -> dict[str, bytes]:
        return {path.relative_to(directory).as_posix(): path.read_bytes()
                for path in directory.rglob("*") if path.is_file()}

    def test_claude_folder_holds_the_plugin_without_maintainer_files(self) -> None:
        self.commit()
        self.build()
        files = self.contents(self.claude)
        self.assertEqual({
            ".claude-plugin/icon.png", ".claude-plugin/plugin.json", "LICENSE", "README.md", "VERSION",
            "adapters/claude/agents/evidence-reviewer.md",
            "adapters/claude/agents/official-docs-researcher.md",
            "catalog.toml", "docs/images/assay-mark.svg", "hooks/hooks.json", "hooks/runtime/cli.py",
            "skills/route-subagents/SKILL.md",
        }, set(files))
        for name, data in files.items():
            source = {".claude-plugin/icon.png": "docs/images/assay-mark.png"}.get(name, name)
            if name != "README.md":
                with self.subTest(name=name):
                    self.assertEqual((self.root / source).read_bytes(), data)
        readme = files["README.md"].decode("utf-8")
        release = "https://github.com/Muratovnik/assay/blob/v1.0.0/"
        self.assertIn(f"[Set up]({release}docs/guide.md#setup) under the [license](LICENSE)", readme)
        self.assertIn("(skills/route-subagents/SKILL.md)", readme)

    def test_a_package_defect_stops_the_build_and_leaves_no_output(self) -> None:
        manifest = json.loads((self.root / ".claude-plugin/plugin.json").read_bytes())
        defects = {
            "version '0.9.0', expected '1.0.0'": (
                ".claude-plugin/plugin.json", assay.json_document({**manifest, "version": "0.9.0"})),
            "missing resource .*/hooks/runtime/cli.py": ("hooks/runtime/cli.py", None),
            "missing resource .*/evidence-reviewer.md": ("adapters/claude/agents/evidence-reviewer.md", None),
            "missing file: docs/gone.md": ("README.md", b"[Gone](docs/gone.md)\n"),
            "hooks/runtime/test_cli.py: test material": ("hooks/runtime/test_cli.py", b"# test\n"),
            "scripts/fixtures/case.json: test material": (
                "skills/route-subagents/scripts/fixtures/case.json", b"{}\n"),
            "assets/evidence.zip: maintainer file or archive": (
                "skills/route-subagents/assets/evidence.zip", b"PK"),
            "references/log.txt: 262144 bytes": (
                "skills/route-subagents/references/log.txt", b"x" * 256 * 1024),
            "repository: .cursor-plugin/plugin.json: version '0.9.0'": (
                ".cursor-plugin/plugin.json", assay.json_document({"name": "assay", "version": "0.9.0"})),
            "found 1024x512": ("docs/images/assay-mark.png", self.png(1024, 512)),
            "Antigravity expects a square logo": (
                "docs/images/assay-mark.svg", b'<svg width="127" height="127"/>'),
        }
        self.commit()
        clean = self.git("rev-parse", "HEAD")
        for number, (message, (name, data)) in enumerate(defects.items()):
            with self.subTest(name=name):
                self.output = self.root / f"dist/{number}"
                self.write(name, data) if data is not None else (self.root / name).unlink()
                self.commit()
                try:
                    with self.assertRaisesRegex(assay.ContractError, message):
                        self.build()
                    self.assertFalse(self.output.exists())
                finally:
                    self.git("reset", "-q", "--hard", clean)
        self.output = self.root / "dist/clean"
        self.build()

    def test_agent_plugin_requires_a_privacy_notice_in_the_source_commit(self) -> None:
        self.write("docs/skills-privacy.md", b" \n")
        self.commit()
        with self.assertRaisesRegex(assay.ContractError, "empty.*docs/skills-privacy.md"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_agent_plugin_folder_adds_a_readme_and_manifest_to_the_openai_files(self) -> None:
        self.write("skills/route-subagents/references/guide.md", b"# Routing guide\n")
        with (self.skill / "SKILL.md").open("ab") as skill:
            skill.write(b"\n[Guide](references/guide.md)\n")
        self.commit()
        self.build()
        files = self.contents(self.output / "agent-plugin")
        with zipfile.ZipFile(self.output / "assay-openai.zip") as archive:
            openai = {name: archive.read(name) for name in archive.namelist()}
        readme = files["README.md"].decode("utf-8")
        self.assertIn("skills only", readme)
        self.assertNotIn("# Fixture", readme)
        self.assertIn("(skills/route-subagents/SKILL.md)", readme)
        repository = "https://github.com/Muratovnik/assay"
        commit = self.git("rev-parse", "HEAD")
        self.assertIn(f"[Privacy policy]({repository}/blob/{commit}/docs/skills-privacy.md)", readme)
        self.assertIn(f"For help with Assay, open a [GitHub issue]({repository}/issues). "
                      "Do not include private code, personal data or credentials.", readme)
        self.assertEqual(b"# Routing guide\n", files["skills/route-subagents/references/guide.md"])
        self.assertEqual({"README.md", ".antigravity-plugin/plugin.json", "assets/logo.svg"},
                         files.keys() - openai.keys())
        self.assertEqual(openai, {name: files[name] for name in openai})
        root = json.loads(files["plugin.json"])
        common = {"name", "version", "author", "homepage", "repository", "license", "keywords"}
        self.assertEqual(common | {"$schema", "description", "extensions"}, root.keys())
        self.assertEqual("https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", root["$schema"])
        self.assertTrue(root["author"]["name"])
        self.assertIn("testing", root["keywords"])
        manifest = json.loads(files[".antigravity-plugin/plugin.json"])
        self.assertEqual(common | {"$schema", "description", "displayName", "logo", "suggestedPrompts"},
                         manifest.keys())
        self.assertEqual("https://antigravity.google/schemas/v1/plugin.json", manifest["$schema"])
        for key in common:
            self.assertEqual(root[key], manifest[key], key)
        for key in ("name", "displayName", "description", "version", "logo", "suggestedPrompts", "author"):
            self.assertTrue(manifest.get(key), key)
        self.assertEqual(root["extensions"]["com.openai"]["interface"]["defaultPrompt"],
                         manifest["suggestedPrompts"])
        for prompt in manifest["suggestedPrompts"]:
            self.assertIn(prompt, readme)
        logo = ElementTree.fromstring(files[manifest["logo"].removeprefix("./")])
        self.assertEqual("-64 -64 640 640", logo.get("viewBox"))

    def test_two_builds_match_and_the_tree_is_what_a_release_commits(self) -> None:
        self.commit()
        self.build()
        first = self.contents(self.output)
        self.output = self.root / "dist/second"
        self.build()
        self.assertEqual(first, self.contents(self.output))
        record = json.loads(first["catalogs.json"])
        self.assertEqual(self.git("rev-parse", "HEAD"), record["commit"])
        committed = self.git("ls-tree", "-r", "--name-only", record["branch"]["tree"]).splitlines()
        self.assertEqual(sorted(name for name in first if "/" in name), sorted(committed))
        self.assertEqual("", self.git("status", "--porcelain"))
        self.assertEqual(
            ["OpenAI", "Anthropic", "Cursor", "Awesome Copilot", "Antigravity", "Kiro", "LobeHub"],
            [item["name"] for item in record["catalogs"]])
        for item in record["catalogs"]:
            with self.subTest(catalog=item["name"]):
                self.assertIn(item["package"], {*record["packages"], "repository"})
                self.assertTrue(item["sources"] and item["read"] and item["submission"])
                if item["package"] in {"claude", "agent-plugin"}:
                    self.assertIn(f"{item['package']}/{item['entry']}", first)

    def test_packages_come_from_the_commit(self) -> None:
        self.commit()
        # Git treats a CRLF checkout of this file as unchanged; the package must not carry it.
        self.write(".gitattributes", b"* text=auto\n")
        self.commit()
        self.write("LICENSE", b"MIT\r\n")
        self.git("add", "LICENSE")
        self.build()
        self.assertEqual(b"MIT\n", (self.claude / "LICENSE").read_bytes())
        self.write("LICENSE", b"Changed\n")
        self.output = self.root / "dist/second"
        with self.assertRaisesRegex(assay.ContractError, "commit the changes"):
            self.build()
        self.assertFalse(self.output.exists())
