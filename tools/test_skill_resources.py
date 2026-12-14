from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.skill_resources import (
    contents_problems, distribution_problems, linked_files, markdown_problems, markdown_targets,
    selection_problems, unreachable_problems,
)


def skill(root: Path, name: str, body: str = "", optional: str | None = None) -> Path:
    path = root / name
    path.mkdir(parents=True)
    metadata = "" if optional is None else f'metadata:\n  assay-optional-skills: "{optional}"\n'
    (path / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: A bounded method.\nlicense: MIT\n{metadata}---\n\n{body}\n",
        encoding="utf-8",
    )
    return path


class SkillResourceTests(unittest.TestCase):
    def test_commonmark_links_not_code_examples(self) -> None:
        text = '''[reference][id]

[id]: <file name.md> "title"

[balanced](a_(b).md)
<img src="image.png"/>
`[not a link](absent.md)`

```md
[example](also-absent.md)
```
'''
        self.assertEqual(
            {"file%20name.md", "a_(b).md", "image.png"}, set(markdown_targets(text))
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / "source.md"
            source.write_text(text + "\n![route](other.md)\n", encoding="utf-8")
            self.assertEqual({root / "file name.md", root / "a_(b).md"}, linked_files(source))

    def test_reference_links_are_validated(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "source.md"
            path.write_text('[one][id]\n\n[id]: missing.md "A title"\n', encoding="utf-8")
            self.assertTrue(markdown_problems(path, root))
            (root / "missing.md").write_text("Present\n", encoding="utf-8")
            self.assertEqual([], markdown_problems(path, root))
            self.assertEqual([], markdown_problems(path, root, require="runtime"))
            (root / "evals").mkdir()
            (root / "evals" / "data.md").touch()
            path.write_text("[one](evals/data.md) [two](./)\n", encoding="utf-8")
            self.assertEqual([], markdown_problems(path, root))
            self.assertEqual(["source.md: not a file './'"], markdown_problems(path, root, require="file"))
            self.assertEqual(["source.md: not a runtime file './'",
                              "source.md: not a runtime file 'evals/data.md'"],
                             sorted(markdown_problems(path, root, require="runtime")))

    def test_section_anchors_are_validated(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "target.md").write_text(
                "# Target\n\n## Report the `Reuse` decision\n\n## Notes\n\n## Notes\n\n"
                "## Условия проекта\n", encoding="utf-8")
            path = root / "source.md"
            for link in ("target.md#report-the-reuse-decision", "target.md#notes-1",
                         "target.md#%D1%83%D1%81%D0%BB%D0%BE%D0%B2%D0%B8%D1%8F-%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82%D0%B0",
                         "#local-part"):
                with self.subTest(link=link):
                    path.write_text(f"# Source\n\n## Local part\n\n[ok]({link})\n", encoding="utf-8")
                    self.assertEqual([], markdown_problems(path, root))
            for link in ("target.md#missing-part", "target.md#notes-2", "#absent"):
                with self.subTest(link=link):
                    path.write_text(f"# Source\n\n[bad]({link})\n", encoding="utf-8")
                    self.assertTrue(markdown_problems(path, root))

    def test_declared_peer_can_be_absent_but_local_resource_cannot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = skill(root, "first", "[peer](../second/SKILL.md)\n[core](references/core.md)", "second")
            self.assertTrue(selection_problems(root, {"first", "second"}))
            (first / "references").mkdir()
            (first / "references/core.md").write_text("Required core.\n", encoding="utf-8")
            self.assertEqual([], selection_problems(root, {"first", "second"}))

    def test_undeclared_unknown_duplicate_self_and_unused_peers_fail(self) -> None:
        for declared in (None, "unknown", "second second", "first", "second unused"):
            with self.subTest(declared=declared), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                skill(root, "first", "[peer](../second/SKILL.md)", declared)
                self.assertTrue(selection_problems(root, {"first", "second", "unused"}))

    def test_optional_declaration_cannot_hide_broken_present_peer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = skill(root, "first", "[peer](../second/absent.md)", "second")
            second = skill(root, "second")
            self.assertTrue(distribution_problems([first, second]))
            (second / "absent.md").write_text("Real criterion.\n", encoding="utf-8")
            self.assertEqual([], distribution_problems([first, second]))

    def test_outside_and_encoded_traversal_fail(self) -> None:
        # These paths are hostile runtime inputs, not repository resources.
        # Construct them from path segments so source dependency inspection
        # does not mistake a deliberate escape fixture for a real dependency.
        filename = "outside.md"
        targets = (
            "/".join(("..", "..", filename)),
            "/".join(("%2e%2e", "%2e%2e", filename)),
            "/" + filename,
        )
        for target in targets:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / "skills"
                root.mkdir()
                skill(root, "first", f"[outside]({target})")
                self.assertTrue(selection_problems(root, {"first"}))

    def test_empty_and_unknown_selection_do_not_pass(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertTrue(selection_problems(root, {"known"}))
            skill(root, "unknown")
            self.assertTrue(selection_problems(root, {"known"}))
            self.assertTrue(distribution_problems([]))

    def test_links_are_rejected_before_copy(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = skill(root, "first")
            external = root / "external.md"
            external.write_text("Must not follow.\n", encoding="utf-8")
            try:
                (first / "linked.md").symlink_to(external)
            except OSError as error:
                self.skipTest(f"symlink unavailable: {error}")
            self.assertTrue(distribution_problems([first]))
            self.assertTrue(selection_problems(root, {"first"}))



class ReachabilityTests(unittest.TestCase):
    """Every file under references/ and examples/ must be linked from SKILL.md itself."""

    def fixture(self, directory: str, body: str = (
        "[core](references/core.md) [deep](references/deep.md#part) "
        "[sample](examples/sample.md)"
    )) -> tuple[Path, Path]:
        root = Path(directory)
        first = skill(root, "first", body)
        (first / "references").mkdir()
        (first / "examples").mkdir()
        (first / "references/core.md").write_text(
            "Core. Read [the deep case](deep.md) when X.\n", encoding="utf-8")
        (first / "references/deep.md").write_text(
            "# Deep\n\n## Part\n\nSee [a sample](../examples/sample.md).\n", encoding="utf-8")
        (first / "examples/sample.md").write_text("Sample.\n", encoding="utf-8")
        return root, first

    def test_complete_skill_passes_when_skill_md_links_every_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root, first = self.fixture(directory)
            self.assertEqual([], unreachable_problems(first, root))
            entry = first / "SKILL.md"
            body = entry.read_text(encoding="utf-8")
            (first / "examples" / "diagram.png").touch()
            body += "\n![diagram](examples/diagram.png)\n"
            entry.write_text(body.replace("[core]", "![core]"), encoding="utf-8")
            self.assertEqual(["first/references/core.md"], [
                issue.split(": ")[0] for issue in unreachable_problems(first, root)
            ])
            entry.write_text(body, encoding="utf-8")
            self.assertEqual([], unreachable_problems(first, root))

    def test_a_file_reached_only_through_another_reference_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root, first = self.fixture(directory, "[core](references/core.md)")
            self.assertEqual(
                ["first/examples/sample.md", "first/references/deep.md"],
                sorted(problem.split(": ")[0] for problem in unreachable_problems(first, root)),
            )

    def test_an_unlinked_reference_fails_naming_the_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root, first = self.fixture(directory)
            (first / "references/orphan.md").write_text("Nobody links this.\n", encoding="utf-8")
            (first / "examples/loose.json").write_text("{}\n", encoding="utf-8")
            problems = unreachable_problems(first, root)
            self.assertEqual(2, len(problems), problems)
            self.assertEqual(
                ["first/examples/loose.json", "first/references/orphan.md"],
                sorted(problem.split(": ")[0] for problem in problems),
            )
            self.assertTrue(all(": not linked from first/SKILL.md" in problem for problem in problems), problems)

    def test_a_link_from_evals_or_a_code_example_or_another_skill_does_not_reach(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root, first = self.fixture(directory)
            (first / "references/orphan.md").write_text("Nobody links this.\n", encoding="utf-8")
            (first / "evals").mkdir()
            (first / "evals/case.md").write_text("[graded](../references/orphan.md)\n", encoding="utf-8")
            skill(root, "second", "[elsewhere](../first/references/orphan.md)\n\n"
                  "`[code](references/orphan.md)`\n\n```md\n[fenced](references/orphan.md)\n```\n")
            self.assertEqual(
                ["first/references/orphan.md"],
                [problem.split(": ")[0] for problem in unreachable_problems(first, root)],
            )

    def test_a_link_chain_that_never_starts_at_skill_md_does_not_reach(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root, first = self.fixture(directory)
            (first / "references/a.md").write_text("[b](b.md)\n", encoding="utf-8")
            (first / "references/b.md").write_text("[a](a.md)\n", encoding="utf-8")
            self.assertEqual(
                ["first/references/a.md", "first/references/b.md"],
                [problem.split(": ")[0] for problem in unreachable_problems(first, root)],
            )


def long_reference(contents: str | None, sections: tuple[str, ...] = ("Alpha", "Beta"),
                   lines: int = 120, intro: int = 2) -> str:
    """A reference file over the threshold, optionally opened with a contents list."""
    body = ["# Topic", ""] + ["Intro."] * intro + [""]
    if contents is not None:
        body += ["## Contents", "", contents, ""]
    for title in sections:
        body += [f"## {title}", "", "Detail.", ""]
    body += ["Filler."] * max(0, lines - len(body))
    return "\n".join(body) + "\n"


class ContentsTests(unittest.TestCase):
    """A reference over 100 lines opens with a Contents list linking every other section."""

    def problems(self, text: str, directory: str, place: str = "references") -> list[str]:
        root = Path(directory)
        first = skill(root, "first", f"[topic]({place}/topic.md)")
        (first / place).mkdir()
        (first / place / "topic.md").write_text(text, encoding="utf-8")
        (first / place / "other.md").write_bytes(b"# Other\n\n## Beta\n")
        return contents_problems(first, root)

    def test_complete_contents_list_passes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            text = long_reference("- [Alpha](#alpha)\n- [Beta](#beta)")
            self.assertEqual([], self.problems(text, directory))

    def test_contents_links_must_navigate_within_this_reference(self) -> None:
        for link in ("[Beta](other.md#beta)", "[Beta](https://example.org/#beta)",
                     "[Beta](//example.org/#beta)", "![Beta](#beta)",
                     '<a href="other.md#beta">Beta</a>'):
            with self.subTest(link=link), tempfile.TemporaryDirectory() as directory:
                text = long_reference("- [Alpha](#alpha)\n- " + link)
                self.assertEqual(["first/references/topic.md: '## Contents' does not link #beta"],
                                 self.problems(text, directory))
        for link in ("[Beta](./top%69c.md#b%65ta)", '<a href="#beta">Beta</a>'):
            with self.subTest(link=link), tempfile.TemporaryDirectory() as directory:
                text = long_reference("- [Alpha](#alpha)\n- " + link)
                self.assertEqual([], self.problems(text, directory))

    def test_link_loop_on_older_python_is_reported_without_aborting_the_check(self) -> None:
        original = Path.resolve

        def resolve(path, *args, **kwargs):
            if path.name == "loop.md":
                raise RuntimeError("Symlink loop")
            return original(path, *args, **kwargs)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = skill(root, "first", "[loop](loop.md)\n\n[topic](references/topic.md)")
            topic = first / "references/topic.md"
            topic.parent.mkdir()
            topic.write_text(long_reference("[Alpha](#alpha)\n[Beta](loop.md#beta)"), encoding="utf-8")
            with patch.object(Path, "resolve", resolve):
                self.assertEqual(["first/references/topic.md: '## Contents' does not link #beta"],
                                 contents_problems(first, root))
                self.assertEqual(["first/references/topic.md: broken or out-of-root link 'loop.md#beta'"],
                                 markdown_problems(topic, root))
                self.assertEqual([], unreachable_problems(first, root))

    def test_short_file_needs_no_contents(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual([], self.problems(long_reference(None, lines=100), directory))

    def test_long_file_without_contents_fails_in_references_and_examples(self) -> None:
        for place in ("references", "examples"):
            with self.subTest(place=place), tempfile.TemporaryDirectory() as directory:
                problems = self.problems(long_reference(None, lines=101), directory, place)
                self.assertEqual(1, len(problems), problems)
                self.assertIn(f"first/{place}/topic.md: over 100 lines", problems[0])

    def test_contents_missing_a_section_names_the_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            problems = self.problems(long_reference("- [Alpha](#alpha)"), directory)
            self.assertEqual(["first/references/topic.md: '## Contents' does not link #beta"], problems)

    def test_contents_must_be_the_first_section_and_near_the_top(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            late_heading = long_reference(None, sections=("Alpha", "Contents", "Beta"))
            self.assertIn("as the first second-level heading", self.problems(late_heading, directory)[0])
        with tempfile.TemporaryDirectory() as directory:
            late_list = long_reference("- [Alpha](#alpha)\n- [Beta](#beta)", intro=100, lines=140)
            self.assertIn("must start within the first 100 lines", self.problems(late_list, directory)[0])

    def test_a_repeated_heading_needs_its_numbered_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            sections = ("Notes", "Notes")
            self.assertEqual([], self.problems(
                long_reference("- [Notes](#notes)\n- [Notes](#notes-1)", sections), directory))
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(
                ["first/references/topic.md: '## Contents' does not link #notes-1"],
                self.problems(long_reference("- [Notes](#notes)", sections), directory),
            )


if __name__ == "__main__":
    unittest.main()
