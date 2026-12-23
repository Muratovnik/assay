"""The search forms AGENTS.md gives leave nested evaluation data out; Git only, no model runs."""
from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKING = ("top.md", "skills/one/SKILL.md", "skills/one/references/evals-method.md", "skills/one/evals.md")
HIDDEN = ("evals/top.md", "skills/one/evals/case.md", "skills/one/evals/deep/nested/key.md",
          "skills/two/references/evals/rubric.md")


class GitSearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        for name in WORKING + HIDDEN:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("marker\n", encoding="utf-8", newline="\n")
        self.git("add", "-A")

    def git(self, *arguments):
        return subprocess.run(["git", *arguments], cwd=self.root, text=True, encoding="utf-8",
                              capture_output=True, check=True).stdout

    def test_the_form_in_the_contract_omits_evals_at_every_depth_and_nothing_else(self):
        contract = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        form = re.search(r"`-- <paths> '(:\([a-z,]+\)[^']+)'`", contract)
        self.assertIsNotNone(form, "AGENTS.md gives no pathspec for a Git search")
        rest = ["--", ".", form[1]]
        for command in (["grep", "--cached", "-l", "marker"], ["ls-files"], ["diff", "--cached", "--name-only"]):
            with self.subTest(command=command):
                self.assertEqual(sorted(WORKING), sorted(self.git(*command, *rest).split()))
        # The form the contract warns about still shows nested data, so this fixture can tell them apart.
        shown = self.git("ls-files", "--", ".", ":(exclude)evals").split()
        self.assertEqual(sorted(set(shown) & set(HIDDEN)), sorted(HIDDEN[1:]))


if __name__ == "__main__":
    unittest.main()
