from __future__ import annotations

import errno
import functools
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import tomllib

import yaml

from tools import assay as aa

CATALOG = """schema = 2

[source]
generated_paths = ["tools/__pycache__"]

[[assets]]
id = "skill/route-subagents"
kind = "skill"
path = "skills/route-subagents"
activation = "automatic"
license = "MIT"
attribution = "Demo contributors"
projections = [
  { client = "codex", root = "agents", path = "skills/route-subagents", mode = "link" },
  { client = "claude", root = "claude", path = "skills/route-subagents", mode = "link" },
]

[[assets]]
id = "profile/evidence-reviewer"
kind = "profile"
path = "profiles/evidence-reviewer.json"
activation = "explicit"
license = "MIT"
attribution = "Demo contributors"
projections = [
  { client = "codex", root = "codex", path = "agents/evidence-reviewer.toml", mode = "render" },
  { client = "claude", root = "claude", path = "agents/evidence-reviewer.md", mode = "render" },
]

[[assets]]
id = "profile/official-docs-researcher"
kind = "profile"
path = "profiles/official-docs-researcher.json"
activation = "explicit"
license = "MIT"
attribution = "Demo contributors"
projections = [
  { client = "codex", root = "codex", path = "agents/official-docs-researcher.toml", mode = "render" },
  { client = "claude", root = "claude", path = "agents/official-docs-researcher.md", mode = "render" },
]
"""

EXPLICIT_SKILL = """
[[assets]]
id = "skill/explicit-example"
kind = "skill"
path = "skills/explicit-example"
activation = "explicit"
license = "MIT"
attribution = "Demo contributors"
projections = [
  { client = "codex", root = "agents", path = "skills/explicit-example", mode = "link" },
  { client = "claude", root = "claude", path = "skills/explicit-example", mode = "link" },
]
"""


def profile(name: str, capabilities: list[str]) -> str:
    return (
        json.dumps(
            {
                "schema_version": 1,
                "name": name,
                "description": f"Read-only {name} role.",
                "capabilities": capabilities,
                "instructions": ["Inspect the supplied evidence and do not mutate it."],
            },
            indent=2,
        )
        + "\n"
    )


README_TABLES = ("README.md", "README.ru.md", "README.zh-CN.md")


def readme_row(name: str) -> str:
    return f"| [{name}](skills/{name}/SKILL.md) | Use it. | Skip it. |\n"


def readme_with_rows(*names: str) -> str:
    return (
        "# Fixture\n\n"
        "| Skill | Use it when | Skip it when |\n"
        "| --- | --- | --- |\n"
        + "".join(readme_row(name) for name in names)
    )


def write_fixture(root: Path, catalog: str = CATALOG) -> None:
    files = {
        "AGENTS.md": "# Fixture instructions\n",
        "CHANGELOG.md": "# Changelog\n",
        "CLAUDE.md": "@AGENTS.md\n",
        "LICENSE": "MIT\n",
        **{name: readme_with_rows("route-subagents") for name in README_TABLES},
        "VERSION": "1.0.0\n",
        "catalog.toml": catalog,
        "profiles/evidence-reviewer.json": profile(
            "evidence-reviewer",
            ["workspace-read", "workspace-search", "read-only-oracle"],
        ),
        "profiles/official-docs-researcher.json": profile(
            "official-docs-researcher",
            ["workspace-read", "workspace-search", "primary-web-research"],
        ),
        "skills/route-subagents/SKILL.md": (
            "---\n"
            "name: route-subagents\n"
            "description: Route bounded Codex or Claude subagent packets.\n"
            "license: MIT\n"
            "---\n\n"
            "# Route subagents\n"
        ),
        "skills/route-subagents/agents/openai.yaml": (
            "interface:\n"
            '  display_name: "Route subagents"\n'
            '  short_description: "Route bounded subagent packets safely"\n'
            '  default_prompt: "Use $route-subagents to route this packet."\n'
        ),
        "tools/check.py": "# fixture entry point\n",
    }
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def add_explicit_skill(root: Path) -> None:
    definition = root / "skills/explicit-example/SKILL.md"
    definition.parent.mkdir(parents=True, exist_ok=True)
    definition.write_text(
        "---\n"
        "name: explicit-example\n"
        "description: Run explicit bounded delivery only when directly invoked.\n"
        "license: MIT\n"
        "---\n\n"
        "# Orchestrated delivery\n",
        encoding="utf-8",
        newline="\n",
    )
    for name in README_TABLES:
        with (root / name).open("a", encoding="utf-8", newline="\n") as readme:
            readme.write(readme_row("explicit-example"))


class FixtureEnvironmentError(RuntimeError):
    """This run's environment refuses what the fixtures need, before any code under test."""


@functools.cache
def hard_link_refusal() -> str:
    """Why a file made in a temporary directory cannot be hard-linked here, or "".

    The installer publishes an adapter through a hard link. A sandbox can let a test
    create that file and refuse to link it, and some volumes have no hard links. The
    three calls are those of the tests and the installer, without its code.
    """
    step = "create a temporary directory"
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
            step = f"write a file in {directory}"
            source = Path(directory) / "source"
            source.write_bytes(b"")
            step = f"hard-link a file in {directory}"
            os.link(source, Path(directory) / "link")
    except OSError as error:
        return f"cannot {step}: {error}"
    return ""


def require_hard_links() -> None:
    """Fail, never skip: a test that did not run has not checked the installer."""
    if refusal := hard_link_refusal():
        raise FixtureEnvironmentError(
            f"the environment, not the installer, stopped these tests: {refusal}"
        )


class HardLinkCase(unittest.TestCase):
    """Tests that install adapters: where that cannot work, one error stands for the class."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        require_hard_links()


class HardLinkCaseTests(unittest.TestCase):
    def outcome(self, link: mock.Mock) -> tuple[unittest.TestResult, list[str]]:
        """Run two installer tests and an independent one with `link` as os.link."""
        ran: list[str] = []

        class Installer(HardLinkCase):
            def install(self) -> None:
                ran.append("installer")
                with tempfile.TemporaryDirectory() as directory:
                    aa.atomic_create(Path(directory) / "adapter", b"")

            test_first = test_second = install

        class Independent(unittest.TestCase):
            def test_other(self) -> None:
                ran.append("independent")

        load = unittest.defaultTestLoader.loadTestsFromTestCase
        result = unittest.TestResult()
        hard_link_refusal.cache_clear()
        self.addCleanup(hard_link_refusal.cache_clear)
        with mock.patch.object(os, "link", link):
            unittest.TestSuite([load(Installer), load(Independent)]).run(result)
        return result, ran

    def test_a_refused_link_is_one_named_error_and_other_tests_run(self) -> None:
        for refusal in (
            PermissionError(errno.EACCES, "Access is denied"),
            OSError(errno.ENOTSUP, "the volume has no hard links"),
        ):
            with self.subTest(refusal=refusal):
                link = mock.Mock(side_effect=refusal)
                result, ran = self.outcome(link)
                self.assertEqual(["independent"], ran)
                self.assertEqual(1, link.call_count)
                self.assertEqual([], result.skipped)
                [(_, report)] = result.errors
                self.assertIn("FixtureEnvironmentError: the environment, not the", report)
                self.assertIn(str(refusal), report)

    def test_a_link_that_works_lets_the_installer_tests_run(self) -> None:
        result, ran = self.outcome(mock.Mock(return_value=None))
        self.assertEqual(["installer", "installer", "independent"], ran)
        self.assertTrue(result.wasSuccessful())

    def test_a_failure_of_the_installer_itself_stays_its_own(self) -> None:
        fault = PermissionError(errno.EACCES, "refused to the installer")
        result, ran = self.outcome(mock.Mock(side_effect=[None, fault, fault]))
        self.assertEqual(["installer", "installer", "independent"], ran)
        self.assertEqual(2, len(result.errors))
        for _, report in result.errors:
            self.assertIn("refused to the installer", report)
            self.assertNotIn("FixtureEnvironmentError", report)


class AgentAssetsTests(unittest.TestCase):
    def test_byte_exact_declaration_covers_payload_and_nothing_else(self) -> None:
        """A `* -text` directory exempts its payload, never the prose beside it.

        The exemption exists for fixtures that carry CRLF or broken encoding on
        purpose. It must not become a way to smuggle a stray CR into a document
        that merely shares their directory, and it must not reach a directory
        that never declared itself.
        """
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".gitattributes").write_text(
                "* -text\n.gitattributes text eol=lf\nREADME.md text eol=lf\n",
                encoding="utf-8",
            )
            kept = aa.still_text(root)
            self.assertEqual({".gitattributes", "README.md"}, kept)

            plain = root / "plain"
            plain.mkdir()
            self.assertIsNone(aa.still_text(plain))

            (root / ".gitattributes").write_text("*.bin -text\n", encoding="utf-8")
            self.assertIsNone(
                aa.still_text(root),
                "a declaration that is not `* -text` exempts nothing",
            )

    def test_evaluation_zip_archives_are_data_and_stay_in_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            archives = []
            for name in ("evidence.zip", "saved/result.ZIP"):
                path = root / "skills/route-subagents/evals" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("original.bin", b"\xff\r\n")
                archives.append((path, path.read_bytes()))

            self.assertEqual([], aa.check(root))
            files, problems = aa.source_paths(root, aa.load_catalog(root))
            self.assertEqual([], problems)
            for path, original in archives:
                with self.subTest(path=path.relative_to(root)):
                    self.assertIn(path, files)
                    self.assertEqual(original, path.read_bytes())

    def test_evaluation_archive_support_keeps_other_data_under_text_rules(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            evaluation = root / "skills/route-subagents/evals"
            evaluation.mkdir()
            payloads = {
                "notes.txt": (b"\xff\n", "invalid UTF-8 at byte 0"),
                "raw.bin": (b"\xff\n", "invalid UTF-8 at byte 0"),
                "README.md": (b"# Evidence\r\n", "CR characters are forbidden; use LF"),
                "evidence.index.json": (b"{}", "missing final LF"),
            }
            for name, (data, _) in payloads.items():
                (evaluation / name).write_bytes(data)

            problems = aa.check(root)
            for name, (_, expected) in payloads.items():
                with self.subTest(name=name):
                    self.assertIn(
                        f"skills/route-subagents/evals/{name}: {expected}", problems
                    )

    def test_generated_directories_are_not_source_at_any_depth(self) -> None:
        # A Python run without -B writes a bytecode cache beside the module it
        # imports, and a nested checkout carries its own .git: neither is source
        # at any depth, so the check reads neither its bytes nor its Markdown.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            skill = root / "skills/route-subagents"
            module = skill / "scripts/route_evidence/cache.py"
            module.parent.mkdir(parents=True)
            module.write_bytes(b"VALUE = 1\n")
            generated = {
                skill / "scripts/route_evidence/__pycache__/cache.cpython-315.pyc":
                    b"\xa7\r\r\n\x00\x00\x00\x00",
                skill / "references/__pycache__/stale.md": b"[gone](missing.md)\n",
                skill / "examples/demo/.git/index": b"DIRC\x00\x00\x00\x02\xff",
                skill / "examples/demo/.git/description.md": b"[gone](missing.md)\n",
            }
            for path, data in generated.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)

            self.assertEqual([], aa.check(root))
            files, problems = aa.source_paths(root, aa.load_catalog(root))
            self.assertEqual([], problems)
            self.assertEqual([], sorted(set(files) & set(generated)))
            self.assertIn(module, files)

    @unittest.skipUnless(shutil.which("git"), "needs Git to build a checkout")
    def test_ignored_files_are_not_source_in_a_git_checkout(self) -> None:
        # Git publishes no ignored file, so a tool cache or a local draft deep
        # in the tree is no input to any walk of the check, whatever its bytes.
        # A file nothing ignores is still read, so the listing cannot hide a
        # defect by coming back empty.
        bad = b"\xff\xfe[gone](missing.md)\r\n"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            (root / ".gitignore").write_bytes(b".ruff_cache/\n*.local.md\n")
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            skill = root / "skills/route-subagents"
            ignored = {
                skill / "scripts/route_evidence/.ruff_cache/0.8/cache": bad,
                skill / "references/notes.local.md": bad,
                skill / "examples/deep/draft.local.md": bad,
            }
            for path, data in ignored.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)

            self.assertEqual([], aa.check(root))
            files, problems = aa.source_paths(root, aa.load_catalog(root), aa.published_tree(root))
            self.assertEqual([], problems)
            self.assertEqual([], sorted(set(files) & set(ignored)))
            self.assertIn(skill / "SKILL.md", files)

            with (skill / "SKILL.md").open("ab") as definition:
                definition.write(b"\n[Private](references/notes.local.md#draft)\n")
            private = skill / "references/notes.local.md"
            problems = aa.check(root)
            self.assertIn("broken or out-of-root link 'references/notes.local.md#draft'", "\n".join(problems))
            private.unlink()
            self.assertEqual(problems, aa.check(root))

            visible = skill / "references/notes.md"
            visible.write_bytes(bad)
            self.assertIn("skills/route-subagents/references/notes.md: invalid UTF-8 at byte 0",
                          aa.check(root))

    @unittest.skipUnless(shutil.which("git"), "needs Git to build a checkout")
    def test_ignored_files_cannot_supply_required_client_or_reader_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            required = ["skills/route-subagents/agents/openai.yaml", "README.ru.md",
                        ".codex-plugin/plugin.json"]
            (root / ".gitignore").write_bytes(("\n".join(required) + "\n").encode())
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            problems = aa.check(root)
            for label in ("missing agents/openai.yaml", "README.ru.md", ".codex-plugin/plugin.json"):
                with self.subTest(label=label):
                    self.assertIn(label, "\n".join(problems))
            subprocess.run(["git", "-C", str(root), "add", "-f", "--", *required], check=True)
            self.assertEqual([], aa.check(root))

    @unittest.skipUnless(shutil.which("git"), "needs Git to build a checkout")
    def test_ignored_declarations_cannot_exempt_files_or_define_shared_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / ".gitignore").write_bytes(b".gitattributes\nskill-sources/\n")
            (root / "skill-sources").mkdir()
            (root / "skill-sources/editorial-core.md").write_bytes(b"Local draft.\n")
            (root / ".gitattributes").write_bytes(b"* -text\n")
            (root / "note.txt").write_bytes(b"bad\r\n")
            self.assertEqual(["note.txt: CR characters are forbidden; use LF"], aa.check(root))

    @unittest.skipUnless(shutil.which("git"), "needs Git to build a checkout")
    def test_only_published_activation_rules_affect_the_source_check(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            rules = "hooks/activation-rules.toml"
            (root / ".gitignore").write_bytes(f"{rules}\n".encode())
            (root / rules).write_bytes(b"bad = [\n")
            self.assertEqual([], aa.check(root))
            subprocess.run(["git", "-C", str(root), "add", "-f", "--", rules], check=True)
            self.assertTrue(any(error.startswith(f"{rules}:") for error in aa.check(root)))

    @unittest.skipUnless(shutil.which("git"), "needs Git to build a checkout")
    def test_missing_render_inputs_are_reported_without_reading_ignored_copies(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            paths = ["VERSION", "profiles/evidence-reviewer.json", "skills/route-subagents/SKILL.md", "CLAUDE.md"]
            (root / ".gitignore").write_bytes(("\n".join(paths) + "\n").encode())
            for name in paths:
                (root / name).write_bytes(b"\xff")
            problems = aa.check(root)
            for missing in (
                "VERSION: required source file is missing",
                "missing canonical assets: profiles/evidence-reviewer.json",
                "skills/route-subagents: missing SKILL.md",
                "CLAUDE.md: required source file is missing",
            ):
                self.assertIn(missing, "\n".join(problems))
            for name in paths:
                (root / name).unlink()
            self.assertEqual(problems, aa.check(root))
            (root / ".gitignore").write_bytes(b"catalog.toml\n")
            self.assertEqual(["catalog.toml: required source file is missing"], aa.check(root))

    @unittest.skipUnless(shutil.which("git"), "needs Git to build a checkout")
    def test_a_tree_inside_another_checkout_is_walked_on_disk(self) -> None:
        # Git answers for the repository that contains a directory. A tree the
        # outer checkout ignores would list no files at all, so only a root
        # that is itself a work tree's top level takes its file set from Git.
        with tempfile.TemporaryDirectory() as directory:
            outer = Path(directory)
            subprocess.run(["git", "init", "-q", str(outer)], check=True)
            (outer / ".gitignore").write_bytes(b"inner/\n")
            root = outer / "inner"
            write_fixture(root)
            aa.write_rendered(root)
            notes = root / "skills/route-subagents/references/notes.md"
            notes.parent.mkdir()
            notes.write_bytes(b"\xff\n")

            self.assertIn("skills/route-subagents/references/notes.md: invalid UTF-8 at byte 0",
                          aa.check(root))

    def test_zip_suffix_does_not_exempt_runtime_or_uncatalogued_paths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            relatives = (
                "skills/route-subagents/references/evidence.zip",
                "skills/route-subagents/assets/evidence.zip",
                "skills/route-subagents/references/evals/evidence.zip",
                "skills/uncatalogued/evals/evidence.zip",
                "docs/evals/evidence.zip",
                "evals/evidence.zip",
            )
            for relative in relatives:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("original.bin", b"\xff\r\n")

            problems = aa.check(root)
            for relative in relatives:
                with self.subTest(path=relative):
                    self.assertTrue(
                        any(problem.startswith(f"{relative}: invalid UTF-8")
                            for problem in problems), problems
                    )

    def test_skill_frontmatter_rejects_reserved_name_words_and_xml_tags(self) -> None:
        definition = "skills/route-subagents/SKILL.md"
        cases = {
            "reserved word in name": (
                "claude-route", "Route bounded subagent packets.",
                "name must not contain the reserved words",
            ),
            "XML tag in description": (
                "route-subagents", "Route <b>bounded</b> subagent packets.",
                "description must not contain XML tags",
            ),
            "self-closing XML tag": (
                "route-subagents", "Route packets.<br/>Then stop.",
                "description must not contain XML tags",
            ),
        }
        for label, (name, description, expected) in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                write_fixture(root)
                aa.write_rendered(root)
                (root / definition).write_text(
                    f"---\nname: {name}\ndescription: {description}\nlicense: MIT\n---\n\n# Route\n",
                    encoding="utf-8", newline="\n",
                )
                problems = aa.check(root)
                self.assertTrue(
                    any(problem.startswith(f"{definition}: {expected}") for problem in problems),
                    problems,
                )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(root)
            aa.write_rendered(root)
            (root / definition).write_text(
                "---\nname: route-subagents\ndescription: Route when cost < budget "
                "and quality > floor, not a claudette.\nlicense: MIT\n---\n\n# Route\n",
                encoding="utf-8", newline="\n",
            )
            problems = [problem for problem in aa.check(root) if problem.startswith(definition)]
            self.assertFalse(
                any("XML" in problem or "reserved" in problem for problem in problems),
                problems,
            )

    def test_repository_check_and_inventory_are_exact(self) -> None:
        self.assertEqual([], aa.check(aa.ROOT))
        catalog = aa.load_catalog(aa.ROOT)
        self.assertEqual(
            {
                "skill/route-subagents",
                "skill/ui-delivery",
                "skill/product-flow-mapping",
                "skill/independent-audit",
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
                "profile/evidence-reviewer",
                "profile/official-docs-researcher",
            },
            {asset.id for asset in catalog.assets},
        )

    def test_owner_gates_do_not_depend_on_external_skill_creator(self) -> None:
        surfaces = (
            aa.ROOT / "AGENTS.md",
            aa.ROOT / "docs" / "architecture.md",
        )
        for path in surfaces:
            with self.subTest(path=path.relative_to(aa.ROOT)):
                self.assertNotIn("skill-creator", path.read_text(encoding="utf-8"))

    def test_delegation_skills_preserve_authority_and_one_level_depth(self) -> None:
        route = (aa.ROOT / "skills/route-subagents/SKILL.md").read_text(
            encoding="utf-8"
        )
        orchestrated = (
            aa.ROOT / "skills/route-subagents/references/writing-and-integration.md"
        ).read_text(encoding="utf-8")
        operations = (
            aa.ROOT / "skills/ui-delivery/SKILL.md"
        ).read_text(encoding="utf-8")
        orchestrated_words = " ".join(orchestrated.split())
        operations_words = " ".join(operations.split())

        self.assertIn("This skill does not grant permission to delegate", route)
        self.assertIn("parallelism alone is never permission to spawn", route)
        self.assertIn("Only the primary/root agent may spawn subagents", route)
        self.assertIn("worker must not spawn additional agents", route)
        self.assertNotIn("Delegate a concrete packet when parallelism", route)

        self.assertIn("Only that primary may spawn subagents", orchestrated_words)
        self.assertIn("Every worker must be told not to spawn", orchestrated_words)
        self.assertIn(
            "This automatic skill does not authorize delegation", operations_words
        )
        self.assertIn(
            "otherwise the primary runs it directly", operations_words
        )

    def test_catalog_rejects_compatibility_paths_and_system_targets(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_fixture(
                root,
                CATALOG.replace(
                    'root = "agents", path = "skills/route-subagents"',
                    'root = "codex", path = "skills/route-subagents"',
                    1,
                ),
            )
            with self.assertRaisesRegex(aa.ContractError, "expected root/path/mode"):
                aa.load_catalog(root)

            write_fixture(
                root,
                CATALOG.replace(
                    'path = "skills/route-subagents", mode = "link"',
                    'path = "skills/.system", mode = "link"',
                    1,
                ),
            )
            with self.assertRaisesRegex(aa.ContractError, "never managed"):
                aa.load_catalog(root)

    def test_evidence_reviewer_oracle_runs_only_where_the_surface_holds_it(self) -> None:
        catalog = aa.load_catalog(aa.ROOT)
        asset = next(
            item for item in catalog.assets if item.id == "profile/evidence-reviewer"
        )
        source = (aa.ROOT / asset.path).read_bytes()
        codex = aa.render_profile(source, asset, "codex").decode("utf-8")
        claude = aa.render_profile(source, asset, "claude").decode("utf-8")
        self.assertNotIn("You may run the caller's declared read-only oracle", codex)
        self.assertIn("did not rerun the oracle", codex)
        self.assertFalse(tomllib.loads(codex)["features"]["shell_tool"])
        self.assertFalse(tomllib.loads(codex)["features"]["apps"])
        # Claude ignores a plugin subagent's permissionMode, so its projection is
        # a bounded reader: no shell, no runtime tool or skill loading.
        tool_line = next(line for line in claude.splitlines() if line.startswith("tools: "))
        self.assertEqual(
            ["Read", "Grep", "Glob"],
            [value.strip() for value in tool_line.removeprefix("tools: ").split(",")],
        )
        self.assertIn("Capabilities unavailable in this projection: read-only-oracle, skill-discovery.", claude)
        self.assertNotIn("You may run the caller's declared read-only oracle", claude)
        self.assertNotIn("Report the oracle you independently reran", claude)
        self.assertIn("read the snapshot-bound receipts in the packet", claude)
        self.assertIn("that you did not rerun the oracle", claude)
        self.assertIn("read the independent-audit criteria the caller includes or names by path", claude)
        self.assertNotIn("permissionMode:", claude)
        # A reviewer that read nothing must not return a clean verdict.
        for projection in (codex, claude):
            self.assertIn("Name the files, diff hunks, and receipts you actually read", projection)

    def test_evidence_reviewer_projects_premise_review_without_a_verdict(self) -> None:
        catalog = aa.load_catalog(aa.ROOT)
        asset = next(item for item in catalog.assets if item.id == "profile/evidence-reviewer")
        source = (aa.ROOT / asset.path).read_bytes()
        codex = tomllib.loads(aa.render_profile(source, asset, "codex").decode("utf-8"))["developer_instructions"]
        claude = aa.render_profile(source, asset, "claude").decode("utf-8")
        for projection in (codex, claude):
            premise = next(paragraph for paragraph in projection.split("\n\n")
                           if paragraph.startswith("For premise_review,"))
            self.assertIn("up to three concrete observations", premise)
            self.assertIn("exact location in a source you read", premise)
            self.assertIn("asks the author one question", premise)
            self.assertIn("evidence gap", premise)
            self.assertIn("Zero observations is a valid result", premise)
            self.assertIn("no overall assessment or verdict", premise)
            # The limit of three is for observations; mismatches with a source go in a list of their own.
            self.assertIn("list every factual mismatch", premise)
            self.assertIn("no limit on their number", premise)
            self.assertIn("then give the list of factual mismatches", projection)
            self.assertIn("When the selected mode requires a verdict, lead with it", projection)
            self.assertNotIn("Lead with the verdict.", projection)
            self.assertIn("an exact artifact or base-to-result snapshot identifier", projection)
            self.assertIn("For decision_review return exactly proceed, change, or stop", projection)
            self.assertIn("For acceptance_review return exactly ship, fix-first, rethink, or inconclusive", projection)
            self.assertIn("For adversarial_review state risk-found or no-material-risk-found", projection)

    def test_codex_profiles_request_no_setting_codex_ignores(self) -> None:
        # Codex keeps the parent session's sandbox whatever a custom agent file
        # asks for, and a role file cannot turn off goals or delegation, so those
        # settings would be configuration it ignores; the instructions hold them.
        catalog = aa.load_catalog(aa.ROOT)
        for asset in aa.profile_assets(catalog):
            with self.subTest(profile=asset.name):
                source = (aa.ROOT / asset.path).read_bytes()
                codex = tomllib.loads(aa.render_profile(source, asset, "codex").decode("utf-8"))
                claude = aa.render_profile(source, asset, "claude").decode("utf-8")
                self.assertNotIn("sandbox_mode", codex)
                self.assertIn(
                    "runs in the parent session's sandbox and approval policy",
                    codex["developer_instructions"],
                )
                self.assertIn("rests on these instructions and the disabled shell tool",
                              codex["developer_instructions"])
                self.assertEqual({"shell_tool": False, "apps": False}, codex["features"])
                self.assertNotIn("agents", codex)
                self.assertIn("do not create goals and do not spawn or delegate to another agent",
                              codex["developer_instructions"])
                self.assertNotIn("parent session's sandbox", claude)

    def test_codex_profiles_name_workspace_reading_unavailable(self) -> None:
        # Codex reads files only through the shell its projection turns off, so a
        # Codex profile cannot read or search the workspace; the packet carries
        # the text. Claude keeps its reading tools.
        catalog = aa.load_catalog(aa.ROOT)
        assets = {item.name: item for item in aa.profile_assets(catalog)}
        packet_only = "review only the text the packet carries"
        reviewer = assets["evidence-reviewer"]
        source = (aa.ROOT / reviewer.path).read_bytes()
        codex = tomllib.loads(aa.render_profile(source, reviewer, "codex").decode("utf-8"))
        claude = aa.render_profile(source, reviewer, "claude").decode("utf-8")
        instructions = codex["developer_instructions"]
        self.assertTrue(instructions.startswith(
            "Capabilities unavailable in this projection: read-only-oracle, "
            "skill-discovery, workspace-read, workspace-search.\n\n"
        ))
        self.assertIn(packet_only, instructions)
        self.assertIn("A load-bearing input the packet names only by path", instructions)
        self.assertIn("names only by path, without its text, is missing: return refused", instructions)
        for projection in (instructions, claude):
            audit = next(part for part in projection.split("\n\n") if "independent-audit criteria" in part)
            self.assertIn("Without file access only inline text counts", audit)
            self.assertIn("use supplied owner criteria and disclose the gap", audit)
        self.assertNotIn(packet_only, claude)
        self.assertNotIn("workspace-read", claude)
        researcher = assets["official-docs-researcher"]
        source = (aa.ROOT / researcher.path).read_bytes()
        codex = tomllib.loads(aa.render_profile(source, researcher, "codex").decode("utf-8"))
        self.assertTrue(codex["developer_instructions"].startswith(
            "Capabilities unavailable in this projection: workspace-read, workspace-search.\n\n"
        ))

    def test_profile_descriptions_explain_local_inputs_before_delegation(self) -> None:
        assets = {asset.name: asset for asset in aa.profile_assets(aa.load_catalog(aa.ROOT))}
        for name, limit, instruction in (
            ("evidence-reviewer", 278, "Paste mode, text, criteria and evidence or gaps"),
            ("official-docs-researcher", 325, "Paste needed text"),
        ):
            with self.subTest(profile=name):
                asset = assets[name]
                source = (aa.ROOT / asset.path).read_bytes()
                codex = tomllib.loads(aa.render_profile(source, asset, "codex").decode())["description"]
                claude = yaml.safe_load(aa.render_profile(source, asset, "claude").decode().split("---\n")[1])
                self.assertIn("No local files", codex)
                self.assertIn(instruction, codex)
                self.assertLessEqual(len(codex), limit)
                self.assertIn("Read", claude["tools"].split(", "))
                self.assertNotIn("No local files", claude["description"])
                self.assertNotIn(instruction, claude["description"])
                self.assertLessEqual(len(claude["description"]), limit)
                with mock.patch.dict(aa.SURFACE_UNAVAILABLE, codex=frozenset({"read-only-oracle"})):
                    readable = tomllib.loads(aa.render_profile(source, asset, "codex").decode())
                self.assertEqual(claude["description"], readable["description"])

    def test_claude_profiles_start_without_the_callers_claude_md(self) -> None:
        catalog = aa.load_catalog(aa.ROOT)
        for asset in aa.profile_assets(catalog):
            with self.subTest(profile=asset.name):
                source = (aa.ROOT / asset.path).read_bytes()
                claude = aa.render_profile(source, asset, "claude").decode("utf-8")
                frontmatter = claude.split("---\n")[1].splitlines()
                self.assertIn("omitClaudeMd: true", frontmatter)
                codex = aa.render_profile(source, asset, "codex").decode("utf-8")
                self.assertNotIn("omitClaudeMd", codex)

    def test_conditional_profile_instructions_are_validated(self) -> None:
        catalog = aa.load_catalog(aa.ROOT)
        asset = next(
            item for item in catalog.assets if item.id == "profile/evidence-reviewer"
        )
        document = json.loads((aa.ROOT / asset.path).read_text(encoding="utf-8"))
        for bad in ({"text": "x", "requires": "primary-web-research"},
                    {"text": "x", "requires": "read-only-oracle", "without": "skill-discovery"},
                    {"text": "", "without": "read-only-oracle"},
                    {"text": "x", "when": "read-only-oracle"},
                    {"requires": "read-only-oracle"}):
            with self.subTest(bad=bad):
                broken = {**document, "instructions": [*document["instructions"], bad]}
                with self.assertRaises(aa.ContractError):
                    aa.render_profile(json.dumps(broken).encode("utf-8"), asset, "claude")

    def test_plan_is_native_deterministic_and_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            before = sorted(
                path.relative_to(base).as_posix() for path in base.rglob("*")
            )
            first = aa.plan_document(root, home)
            second = aa.plan_document(root, home)
            after = sorted(
                path.relative_to(base).as_posix() for path in base.rglob("*")
            )
            self.assertEqual(first, second)
            self.assertEqual(before, after)
            self.assertEqual(3, first["schema"])
            self.assertEqual({"schema", "source_root", "version", "entries"}, set(first))
            targets = {entry["target"] for entry in first["entries"]}
            self.assertIn(str(home / ".agents/skills/route-subagents"), targets)
            self.assertIn(str(home / ".claude/skills/route-subagents"), targets)
            self.assertNotIn(".codex\\skills", "\n".join(targets))
            self.assertNotIn(".codex/skills", "\n".join(targets))
            claude_skill = next(
                entry
                for entry in first["entries"]
                if entry["asset"] == "skill/route-subagents"
                and entry["client"] == "claude"
            )
            self.assertEqual(
                str(home / ".agents/skills/route-subagents"), claude_skill["source"]
            )
            self.assertTrue(
                all(
                    entry["rollback"]["operation"] == "remove-only-if-exact"
                    for entry in first["entries"]
                )
            )

    def test_install_preflight_refuses_a_real_directory_without_partial_writes(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            foreign = home / ".claude/skills/route-subagents"
            foreign.mkdir(parents=True)
            (foreign / "foreign.txt").write_text("keep\n", encoding="utf-8")
            with self.assertRaisesRegex(aa.ContractError, "refused foreign targets"):
                aa.install_links(root, home)
            self.assertFalse(aa.lexists(home / ".agents/skills/route-subagents"))
            self.assertEqual(
                "keep\n", (foreign / "foreign.txt").read_text(encoding="utf-8")
            )

    def test_install_preflight_refuses_a_foreign_link(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home, foreign_source = (
                base / "source",
                base / "home",
                base / "foreign",
            )
            root.mkdir()
            home.mkdir()
            foreign_source.mkdir()
            write_fixture(root)
            target = home / ".agents/skills/route-subagents"
            target.parent.mkdir(parents=True)
            os.symlink(foreign_source, target, target_is_directory=True)
            with self.assertRaisesRegex(aa.ContractError, "refused foreign targets"):
                aa.install_links(root, home)
            self.assertTrue(aa.same_path(aa.link_destination(target), foreign_source))
            self.assertFalse((home / ".codex/agents/evidence-reviewer.toml").exists())

    def test_linked_parent_is_rejected_before_any_write(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home, foreign_parent = (
                base / "source",
                base / "home",
                base / "foreign",
            )
            root.mkdir()
            home.mkdir()
            foreign_parent.mkdir()
            write_fixture(root)
            os.symlink(foreign_parent, home / ".agents", target_is_directory=True)
            with self.assertRaisesRegex(aa.ContractError, "ancestor"):
                aa.install_links(root, home)
            self.assertFalse((home / ".codex/agents/evidence-reviewer.toml").exists())
            self.assertEqual([], list(foreign_parent.iterdir()))


class InstallerTests(HardLinkCase):
    def test_current_catalog_installs_without_its_retired_skills(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            aa.install_links(aa.ROOT, home)
            self.assertFalse((home / ".agents/skills/orchestrated-delivery").exists())
            self.assertFalse((home / ".claude/skills/avoid-ai-design").exists())
            self.assertTrue((home / ".agents/skills/route-subagents/SKILL.md").is_file())
            aa.uninstall_links(aa.ROOT, home)

    def test_install_and_uninstall_touch_only_exact_entries(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source&A%Z", base / "home&A%Z"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            system = home / ".codex/skills/.system/owned.txt"
            system.parent.mkdir(parents=True)
            system.write_text("codex-owned\n", encoding="utf-8")

            actions = aa.install_links(root, home)
            self.assertTrue(all(action.startswith("INSTALLED ") for action in actions))
            plan = aa.native_plan(root, home)
            self.assertTrue(all(aa.entry_state(entry)[0] == "exact" for entry in plan))
            self.assertEqual("codex-owned\n", system.read_text(encoding="utf-8"))
            self.assertTrue(
                aa.same_path(
                    aa.link_destination(home / ".claude/skills/route-subagents"),
                    home / ".agents/skills/route-subagents",
                )
            )
            self.assertTrue(
                all(
                    action.startswith("NOOP ")
                    for action in aa.install_links(root, home)
                )
            )

            removed = aa.uninstall_links(root, home)
            self.assertTrue(all(action.startswith("REMOVED ") for action in removed))
            self.assertTrue(all(not aa.lexists(entry.target) for entry in plan))
            self.assertTrue((root / "skills/route-subagents/SKILL.md").is_file())
            self.assertEqual("codex-owned\n", system.read_text(encoding="utf-8"))

    def test_client_selection_keeps_the_link_chain_whole(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            codex_skill = home / ".agents/skills/route-subagents"
            claude_skill = home / ".claude/skills/route-subagents"
            claude_profile = home / ".claude/agents/evidence-reviewer.md"

            self.assertEqual(
                {"codex"},
                {entry.client for entry in aa.native_plan(root, home, ["codex"])},
            )
            with self.assertRaisesRegex(aa.ContractError, "unknown client selection"):
                aa.native_plan(root, home, ["cursor"])
            with self.assertRaisesRegex(aa.ContractError, "broken link chain"):
                aa.install_links(root, home, ["claude"])
            self.assertFalse(aa.lexists(claude_skill))

            aa.install_links(root, home)
            with self.assertRaisesRegex(aa.ContractError, "broken link chain"):
                aa.uninstall_links(root, home, ["codex"])
            self.assertTrue(aa.lexists(codex_skill))

            removed = aa.uninstall_links(root, home, ["claude"])
            self.assertTrue(all(action.startswith("REMOVED ") for action in removed))
            self.assertFalse(aa.lexists(claude_skill))
            self.assertFalse(aa.lexists(claude_profile))
            self.assertTrue(
                all(
                    aa.entry_state(entry)[0] == "exact"
                    for entry in aa.native_plan(root, home, ["codex"])
                )
            )

            aa.install_links(root, home, ["claude"])
            self.assertTrue(
                all(
                    aa.entry_state(entry)[0] == "exact"
                    for entry in aa.native_plan(root, home)
                )
            )

    def test_codex_only_selection_leaves_claude_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root, CATALOG + EXPLICIT_SKILL)
            add_explicit_skill(root)

            actions = aa.install_links(root, home, ["codex"])
            self.assertTrue(all(action.startswith("INSTALLED ") for action in actions))
            self.assertFalse((home / ".claude").exists())
            options = aa.parser().parse_args(
                ["uninstall-links", "--client", "claude", "--client", "codex"]
            )
            self.assertEqual(["claude", "codex"], options.clients)

    def test_profile_only_selection_leaves_skills_to_a_plugin(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root, CATALOG + EXPLICIT_SKILL)
            add_explicit_skill(root)
            codex_skill = home / ".agents/skills/route-subagents"
            codex_profile = home / ".codex/agents/evidence-reviewer.toml"

            def profile_targets(client: str) -> list[Path]:
                targets = [
                    entry.target
                    for entry in aa.native_plan(root, home, [client], ["profile"])
                ]
                self.assertEqual(2, len(targets))
                return targets

            self.assertEqual(
                {("render", "profile")},
                {
                    (entry.mode, entry.asset_id.split("/")[0])
                    for entry in aa.native_plan(root, home, kinds=["profile"])
                },
            )
            with self.assertRaisesRegex(aa.ContractError, "unknown kind selection"):
                aa.native_plan(root, home, kinds=["hook"])

            # A plugin owns the Claude skills, so the skill link chain may not
            # block installing profiles.
            actions = aa.install_links(root, home, ["claude"], ["profile"])
            self.assertEqual(
                [f"INSTALLED {target}" for target in profile_targets("claude")],
                actions,
            )
            self.assertFalse(aa.lexists(home / ".claude/skills"))

            # Moving Codex from links to a plugin removes the skill links and
            # keeps the profiles it still needs.
            aa.install_links(root, home, ["codex"])
            self.assertTrue(aa.lexists(codex_skill))
            removed = aa.uninstall_links(root, home, ["codex"], ["skill"])
            self.assertTrue(all(action.startswith("REMOVED ") for action in removed))
            self.assertFalse(aa.lexists(codex_skill))
            self.assertFalse(aa.lexists(home / ".agents/skills/explicit-example"))
            self.assertTrue(codex_profile.is_file())
            self.assertEqual(
                [f"NOOP {target}" for target in profile_targets("codex")],
                aa.install_links(root, home, ["codex"], ["profile"]),
            )
            self.assertFalse(aa.lexists(codex_skill))

            options = aa.parser().parse_args(
                ["install-links", "--client", "codex", "--kind", "profile"]
            )
            self.assertEqual(["profile"], options.kinds)
            self.assertIsNone(aa.parser().parse_args(["plan"]).kinds)

    def test_skill_selection_still_keeps_the_link_chain_whole(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            aa.install_links(root, home)
            with self.assertRaisesRegex(aa.ContractError, "broken link chain"):
                aa.uninstall_links(root, home, ["codex"], ["skill"])
            self.assertTrue(aa.lexists(home / ".agents/skills/route-subagents"))
            # Profiles never take part in the chain, so they can still go alone.
            removed = aa.uninstall_links(root, home, ["codex"], ["profile"])
            self.assertTrue(all(action.startswith("REMOVED ") for action in removed))
            self.assertTrue(aa.lexists(home / ".claude/skills/route-subagents"))

    def test_uninstall_refuses_modified_adapter_before_removing_links(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            aa.install_links(root, home)
            adapter = home / ".codex/agents/evidence-reviewer.toml"
            adapter.write_text("locally changed\n", encoding="utf-8")
            with self.assertRaisesRegex(aa.ContractError, "refused foreign targets"):
                aa.uninstall_links(root, home)
            self.assertTrue(aa.lexists(home / ".agents/skills/route-subagents"))
            self.assertEqual("locally changed\n", adapter.read_text(encoding="utf-8"))

    def test_install_failure_after_creation_removes_every_new_exact_entry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            real_create = aa.create_entry
            calls = 0

            def fail_second(entry: aa.PlannedEntry, selected_home: Path) -> None:
                nonlocal calls
                calls += 1
                real_create(entry, selected_home)
                if calls == 2:
                    raise OSError("injected post-creation failure")

            with (
                mock.patch.object(aa, "create_entry", side_effect=fail_second),
                self.assertRaisesRegex(OSError, "injected post-creation failure"),
            ):
                aa.install_links(root, home)
            self.assertTrue(
                all(
                    not aa.lexists(entry.target) for entry in aa.native_plan(root, home)
                )
            )

    def test_adapter_publish_failure_removes_its_hardlink_and_temporary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            real_link = os.link

            def fail_after_link(source: Path, target: Path) -> None:
                real_link(source, target)
                raise OSError("injected post-link failure")

            with (
                mock.patch.object(os, "link", side_effect=fail_after_link),
                self.assertRaisesRegex(OSError, "injected post-link failure"),
            ):
                aa.install_links(root, home)
            self.assertTrue(
                all(
                    not aa.lexists(entry.target) for entry in aa.native_plan(root, home)
                )
            )
            self.assertEqual([], list(home.rglob("*.tmp")))

    def test_uninstall_failure_recreates_each_entry_already_removed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, home = base / "source", base / "home"
            root.mkdir()
            home.mkdir()
            write_fixture(root)
            aa.install_links(root, home)
            real_remove = aa.remove_entry
            calls = 0

            def fail_second(entry: aa.PlannedEntry) -> None:
                nonlocal calls
                calls += 1
                real_remove(entry)
                if calls == 2:
                    raise OSError("injected post-removal failure")

            with (
                mock.patch.object(aa, "remove_entry", side_effect=fail_second),
                self.assertRaisesRegex(OSError, "injected post-removal failure"),
            ):
                aa.uninstall_links(root, home)
            self.assertTrue(
                all(
                    aa.entry_state(entry)[0] == "exact"
                    for entry in aa.native_plan(root, home)
                )
            )


if __name__ == "__main__":
    unittest.main()
