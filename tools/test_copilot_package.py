from __future__ import annotations

import unittest

from tools.asset_formats import ContractError, FRONTMATTER, yaml_mapping
from tools.copilot_package import local_skills


def entry(name: str, peer: str, body: str) -> bytes:
    return (
        f"---\nname: {name}\nlicense: MIT\nmetadata:\n"
        f"  audience: developers\n  assay-optional-skills: {peer}\n---\n\n{body}"
    ).encode()


class CopilotPackageTests(unittest.TestCase):
    def test_follow_each_condition_through_a_cycle_without_extra_entries(self) -> None:
        files = {
            "a/SKILL.md": entry("a", "b", "# Start\n[Check](../b/SKILL.md#before)\n"
                                "[Check](../b/SKILL.md#after)\n[Check](../b/SKILL.md#after)\n"),
            "b/SKILL.md": entry("b", "a", "# Before\n[Guide](references/guide.md)\n# After\n"),
            "b/references/guide.md": b"[Back](../SKILL.md#before) [Return](../../a/SKILL.md#start)\n"
                                     b"[Online](https://example.org/) [Here](#here)\n# Here\n",
            "b/scripts/tool.py": b"import helper\n",
            "b/scripts/helper.py": b"VALUE = 1\n",
            "b/agents/openai.yaml": b"interface: {}\n",
        }
        package = local_skills(files, {"a", "b"})
        self.assertEqual(package, local_skills(dict(reversed(files.items())), {"b", "a"}))
        self.assertEqual({name for name in package if name.lower().endswith("/skill.md")},
                         {"a/SKILL.md", "b/SKILL.md"})
        start = package["a/SKILL.md"].decode()
        header = FRONTMATTER.match(start)
        self.assertIsNotNone(header)
        self.assertEqual(yaml_mapping(header["body"], label="a"), {
            "name": "a", "license": "MIT", "metadata": {"audience": "developers"},
        })
        self.assertEqual(start[header.end():], "\n# Start\n[Check](assets/peers/b/method.md#before)\n"
                         "[Check](assets/peers/b/method.md#after)\n[Check](assets/peers/b/method.md#after)\n")
        peer = "a/assets/peers/b/"
        self.assertIn(b"[Guide](references/guide.md)", package[peer + "method.md"])
        self.assertEqual(package[peer + "references/guide.md"],
                         b"[Back](../method.md#before) [Return](../../../../SKILL.md#start)\n"
                         b"[Online](https://example.org/) [Here](#here)\n# Here\n")
        for path in ("scripts/tool.py", "scripts/helper.py"):
            self.assertEqual(package[peer + path], files["b/" + path])
        self.assertNotIn(peer + "agents/openai.yaml", package)
        self.assertEqual(package["b/agents/openai.yaml"], files["b/agents/openai.yaml"])

    def test_a_reference_alone_does_not_import_an_unrelated_method(self) -> None:
        package = local_skills({
            "a/SKILL.md": entry("a", "b", "[Guide](../b/references/guide.md#use)"),
            "b/SKILL.md": entry("b", "a", "[A](../a/SKILL.md)"),
            "b/references/guide.md": b"# Use\n",
        }, {"a", "b"})
        self.assertEqual(package["a/assets/peers/b/references/guide.md"], b"# Use\n")
        self.assertNotIn("a/assets/peers/b/method.md", package)

    def test_reject_ambiguous_destinations_and_missing_resources(self) -> None:
        files = {"a/SKILL.md": entry("a", "b", "[B](../b/SKILL.md)"),
                 "b/SKILL.md": entry("b", "a", "[A](../a/SKILL.md)")}
        for change, error in [
            ({"a/assets/peers/b/method.md": b"own"}, "unexpected skill resource"),
            ({"b/examples/Skill.md": b"extra"}, "extra skill entry"),
            ({"b/method.md": b"other", "a/SKILL.md": entry("a", "b", "[One](../b/SKILL.md) "
                                                         "[Two](../b/method.md)")}, "ambiguous destination"),
            ({"a/SKILL.md": entry("a", "b", "[Missing](../b/missing.md)")}, "unavailable resource"),
            ({"a/SKILL.md": entry("a", "b", "[B][id]\n\n[id]: ../b/SKILL.md\n")}, "unsupported link"),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ContractError, error):
                local_skills(files | change, {"a", "b"})
