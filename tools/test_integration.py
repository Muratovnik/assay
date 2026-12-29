"""Run the trusted entry point against real commits and a small gate set."""

from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

import yaml

from tools.test_manifest_copy import git

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("tools/check.py", "tools/integration.py", "tools/native_links.py",
           "hooks/runtime/__init__.py", "hooks/runtime/acceptance.py", "hooks/runtime/activation.py")

# A producer with its own inputs and no access to the oracle.
PRODUCER = """
import json
from pathlib import Path
import sys
if len(sys.argv) == 1:
    print("compatibility fixture: PASS")
    raise SystemExit(0)
root, home = Path(__file__).resolve().parents[1], Path(sys.argv[2])
case = Path("case").read_text()
if case == "absent":
    raise SystemExit(0)
if case == "drift":
    Path("case").write_text("revised")
if case == "interrupted":
    raise SystemExit(130)
if case == "verdict":
    print('{"confirmed": true}')
    raise SystemExit(0)
rows = []
for name in ("red", "blue"):
    source = name if case != "swap" else ("blue" if name == "red" else "red")
    native = home / ".agents/skills" / name
    rows.append(["skill/" + name, "claude", str(home / ".claude/skills" / name), str(native), "link"])
    rows.append(["skill/" + name, "codex", str(native), str(root / "skills" / source), "link"])
print(json.dumps(rows[::-1]))
"""


@unittest.skipUnless(shutil.which("git"), "needs Git for local commits")
class Integration(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "candidate"
        self.root.mkdir()
        git(self.root, "init", "-q")
        git(self.root, "commit", "--allow-empty", "-qm", "test: before the receiver")
        for name in MODULES:
            target = self.root / name
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, target)
        self.runner = Path(directory.name) / "integration.py"
        shutil.copyfile(self.root / "tools/integration.py", self.runner)
        self.write(".gitignore", ".cache/\n")
        self.write(".gitattributes", "* text=auto eol=lf\n")
        self.write("tools/compatibility_fixture.py", PRODUCER)
        self.write("tools/test_sample.py", """
            import unittest
            class Sample(unittest.TestCase):
                def test_sample(self):
                    pass
        """)
        self.write("tools/assay.py", """
            def main(argv):
                print("check: PASS")
                return 0
        """)
        self.append("tools/check.py", "GATES = GATES[:3]")
        self.append("tools/native_links.py", "EXPECTED_ASSETS = {'skill/red', 'skill/blue'}")
        self.write("case", "original")
        self.base = self.commit()

    def write(self, name, content):
        (self.root / name).write_text(textwrap.dedent(content), encoding="utf-8", newline="\n")

    def append(self, name, content):
        if name == "tools/check.py":
            script = (self.root / name).read_text("utf-8")
            entry = 'if __name__ == "__main__":'
            self.write(name, script.replace(entry, content + "\n\n" + entry))
            return
        with (self.root / name).open("a", encoding="utf-8", newline="\n") as stream:
            stream.write("\n" + content + "\n")

    def commit(self):
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "test: exercise the receiver")
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()

    def run_checks(self, candidate, code, message, *, base=None):
        completed = subprocess.run(
            [sys.executable, "-I", "-B", str(self.runner), base or self.base, candidate],
            cwd=self.root, capture_output=True, text=True,
            env=dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"),
        )
        output = completed.stdout + completed.stderr
        self.assertEqual(code, completed.returncode, output)
        self.assertIn(message, output)
        self.assertIn(candidate, output)
        return output

    def test_base_catches_removed_or_dummy_commands_and_edited_oracle_before_launch(self):
        for change in ("GATES = GATES[:1]",
                       "GATES = (GATES[0],) + tuple((name, ('-c', 'pass')) for name, _ in GATES[1:])"):
            with self.subTest(change=change):
                self.append("tools/check.py", change)
                output = self.run_checks(self.commit(), 1, "tools/check.py")
                self.assertNotIn("source check", output)
                git(self.root, "restore", "--source", self.base, "tools/check.py")
        self.append("hooks/runtime/activation.py", "MAX_CUE += 1")
        output = self.run_checks(self.commit(), 1, "hooks/runtime/activation.py")
        self.assertNotIn("source check", output)
        git(self.root, "restore", "--source", self.base, "hooks/runtime/activation.py")
        self.write("unittest.py", "raise RuntimeError('must never replace the test runner')")
        self.run_checks(self.commit(), 1, "Checks changed without approval")
        self.write("case", "swap")
        self.write("tools/native_links.py", "raise RuntimeError('must never be imported')")
        self.write("tools/compatibility_fixture.py", "print('PASS')")
        output = self.run_checks(self.commit(), 1, "tools/native_links.py")
        self.assertIn("tools/compatibility_fixture.py", output)

    def test_observation_is_specific_to_the_checked_commit(self):
        self.write("case", "reverse")
        old = self.commit()
        output = self.run_checks(old, 0, "native plan matched")
        for label in ("source check", "unit suite", "compatibility fixture"):
            self.assertEqual(1, output.count(label), output)
        self.write("case", "swap")
        candidate = self.commit()
        self.run_checks(old, 2, "clean checkout")
        output = self.run_checks(candidate, 1, "native plan: missing")
        self.assertIn("extra", output)
        self.assertIn("skill/blue", output)
        self.write("case", "corrected")
        self.run_checks(self.commit(), 0, "native plan matched")

    def test_unavailable_evidence_and_drift_do_not_confirm(self):
        for case in ("absent", "verdict", "interrupted", "drift"):
            with self.subTest(case=case):
                self.write("case", case)
                candidate = self.commit()
                reason = {"drift": "clean checkout", "interrupted": "FAILED (compatibility fixture)"}
                self.run_checks(candidate, 2, reason.get(case, "no valid result"))

    def test_workflow_selects_base_before_running_the_candidate(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/check.yml").read_text("utf-8"))
        self.assertEqual({"contents": "read"}, workflow["permissions"])
        self.assertTrue(workflow["concurrency"]["cancel-in-progress"])
        steps = workflow["jobs"]["check"]["steps"]
        self.assertFalse(steps[0]["with"]["persist-credentials"])
        select, gates = [s for s in steps if s.get("name") in {"Select trusted checks", "Every gate"}]
        self.assertEqual("${{ vars.ASSAY_APPROVED_CHECKS }}", select["env"]["APPROVED_CHECKS"])
        self.assertEqual("${{ github.event.pull_request.base.sha }}", select["env"]["PR_BASE"])

        def action(step, env):
            self.assertEqual("python -I -B {0}", step["shell"])
            return subprocess.run([sys.executable, "-I", "-B", "-c", step["run"]],
                                  env=env, cwd=self.root, capture_output=True, text=True)

        self.append("tools/check.py", "GATES = GATES[1:]")
        candidate = self.commit()
        git(self.root, "update-ref", "refs/remotes/origin/main", self.base)
        git(self.root, "commit", "--allow-empty", "-qm", "test: advance")
        latest = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        env_file = self.root.parent / "environment"
        before = subprocess.check_output(["git", "rev-parse", self.base + "^"],
                                         cwd=self.root, text=True).strip()
        for event, approval, expected, code in (
            ("push", candidate, self.base, 1),
            ("pull_request", "", self.base, 1),
            ("push", latest, latest, 0),
        ):
            with self.subTest(event=event, approval=approval):
                env_file.write_text("")
                env = dict(os.environ, GITHUB_SHA=latest, GITHUB_EVENT_NAME=event,
                           PR_BASE=self.base if event == "pull_request" else "",
                           APPROVED_CHECKS=approval, GITHUB_ENV=str(env_file),
                           GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
                selection = action(select, env)
                self.assertEqual(0, selection.returncode, selection.stderr)
                self.assertEqual(f"CHECK_BASE={expected}", env_file.read_text().strip())
                result = action(gates, dict(env, CHECK_BASE=expected))
                self.assertEqual(code, result.returncode, result.stdout + result.stderr)
                self.assertIn("Checks changed" if code else "confirmed", result.stdout)
        first = action(gates, dict(env, CHECK_BASE=before, APPROVED_CHECKS=""))
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertIn("no independent result", first.stdout)
        self.assertIn("check --all: PASS", first.stdout)
        self.assertNotIn("confirmed", first.stdout)

    def test_adopting_a_revised_oracle_and_retiring_a_gate_requires_an_external_revision(self):
        self.append("tools/check.py", "GATES = GATES[1:]")
        self.append("tools/native_links.py", "EXPECTED_ASSETS.add('skill/green')")
        self.write("tools/compatibility_fixture.py", PRODUCER.replace(
            '("red", "blue")', '("red", "blue", "green")'))
        revised = self.commit()
        self.run_checks(revised, 1, "Checks changed without approval")
        self.write("case", "swap")
        self.run_checks(self.commit(), 1, "native plan: missing", base=revised)
        self.write("case", "corrected")
        output = self.run_checks(self.commit(), 0, "native plan matched", base=revised)
        self.assertNotIn("source check", output)
