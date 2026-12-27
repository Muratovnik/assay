from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import manifest_copy as mc

TRACKED = {
    "AGENTS.md": b"# Instructions\n",
    "skills/demo/SKILL.md": b"---\nname: demo\n---\n",
    "skills/demo/references/notes.md": b"Notes.\n",
    "tools/run.py": b"print('run')\n",
}


def git(repository: Path, *arguments: str) -> None:
    # Without this machine's own configuration, whose hooks would run on every fixture commit,
    # and with the locks a release tool may turn off, so that `git status` refreshes the index.
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_OPTIONAL_LOCKS="1")
    subprocess.run(["git", "-C", str(repository), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    *arguments], check=True, capture_output=True, env=env)


def contents(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


@unittest.skipUnless(shutil.which("git"), "needs Git to build a revision")
class ManifestCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Making the released repository took two thirds of this module's time, so it is
        # made once. Tests get a copy and never the ready one.
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.released = Path(directory.name) / "repository"
        for relative, data in TRACKED.items():
            path = cls.released / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        git(cls.released, "init", "-q")
        git(cls.released, "add", ".")
        git(cls.released, "commit", "-q", "-m", "release")
        git(cls.released, "tag", "v1.0.0")
        cls.as_made = contents(cls.released)

    def keep_released(self):
        changed = sorted({path for path, _ in self.as_made.items() ^ contents(self.released).items()})
        self.assertEqual([], changed, "this test changed the repository the others copy")

    def setUp(self):
        self.addCleanup(self.keep_released)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        self.repository = base / "repository"
        self.installed = base / "cache" / "1.0.0"
        self.output = base / "snapshot"
        self.restored = base / "restored"
        shutil.copytree(self.released, self.repository)
        for relative, data in TRACKED.items():
            self.add(relative, data)

    def add(self, relative: str, data: bytes = b"x\n") -> None:
        path = self.installed / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def copied(self) -> set[str]:
        tree = self.output / mc.TREE
        return {path.relative_to(tree).as_posix() for path in tree.rglob("*") if path.is_file()}

    def remove_fixture_blob(self):
        oid = subprocess.check_output(["git", "-C", str(self.repository), "rev-parse", "HEAD:AGENTS.md"])
        name = oid.decode().strip()
        blob = self.repository / ".git" / "objects" / name[:2] / name[2:]
        blob.rename(self.repository / "absent-blob")

    def assert_restore(self, repository: Path, expected: int = 0) -> None:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
            result = mc.main(["--restore", str(self.output), "--repository", str(repository),
                              "--output", str(self.restored)])
        self.assertEqual(expected, result, errors.getvalue())

    def make_link(self, path: Path, target: str | Path, *, directory: bool = False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                self.skipTest("creating a symbolic link requires Windows developer mode")
            raise

    def test_clean_checkout_restores_from_git_without_copying_files_or_foreign_trees(self):
        # A cache that points at a checkout carries its Git metadata and its
        # ignored evidence, earlier snapshots with their own .git included.
        self.add(".git/HEAD", b"ref: refs/heads/main\n")
        self.add(".git/objects/ab/cdef", b"\x78\x01")
        self.add(".private/release/before/trees/cache/.git/config")
        self.add(".private/release/before/trees/cache/AGENTS.md")
        self.add(".in_use/4242", b"")
        self.add("skills/demo/references/draft.md")

        report = mc.copy_by_manifest(self.repository, "v1.0.0", self.installed, self.output)

        self.assertEqual(set(), self.copied())
        self.assertEqual("git", report["storage"])
        mc.restore_snapshot(self.repository, self.output, self.restored)
        self.assertEqual(set(TRACKED), {p.relative_to(self.restored).as_posix()
                                       for p in self.restored.rglob("*") if p.is_file()})
        for relative, data in TRACKED.items():
            self.assertEqual(data, (self.restored / relative).read_bytes())
        self.assertEqual({"same"}, {entry["status"] for entry in report["files"]})
        self.assertEqual(
            [(".git/", 2), (".in_use/", 1), (".private/", 2), ("skills/demo/references/draft.md", 1)],
            sorted((entry["path"], entry["files"]) for entry in report["unlisted"]))
        written = json.loads((self.output / mc.REPORT).read_text("utf-8"))
        self.assertEqual(written, report)
        self.assertEqual(40, len(report["revision"]))

    def test_comparison_finds_every_difference_and_leaves_a_stale_index_alone(self):
        # The cache is a checkout whose index is legitimately stale: same bytes, newer times.
        shutil.copytree(self.repository / ".git", self.installed / ".git")
        for relative in TRACKED:
            os.utime(self.installed / relative, (1_000_000_000, 1_000_000_000))
        before = contents(self.installed)

        commit, differences = mc.tree_differences(self.repository, "v1.0.0", self.installed)
        self.assertEqual([], differences)
        self.assertEqual(40, len(commit))

        self.add("AGENTS.md", b"# Edited by hand\n")
        (self.installed / "tools/run.py").unlink()
        self.add("hooks/draft.py")
        _, differences = mc.tree_differences(self.repository, "v1.0.0", self.installed)
        self.assertEqual(["changed: AGENTS.md", "missing: tools/run.py", "not in the revision: hooks/"], differences)
        metadata = {name for name in before if name.startswith(".git/")}
        self.assertEqual({name: before[name] for name in metadata},
                         {name: data for name, data in contents(self.installed).items() if name.startswith(".git/")})
        # The same question put to Git inside the cache does rewrite the index.
        git(self.installed, "status")
        self.assertNotEqual(before[".git/index"], (self.installed / ".git/index").read_bytes())

    def test_changed_and_missing_installed_files_are_recorded(self):
        # The snapshot keeps the bytes the client really has, and says where
        # they differ from the release.
        self.add("AGENTS.md", b"# Edited by hand\n")
        (self.installed / "tools/run.py").unlink()

        report = mc.copy_by_manifest(self.repository, "v1.0.0", self.installed, self.output)

        status = {entry["path"]: entry["status"] for entry in report["files"]}
        self.assertEqual("changed", status["AGENTS.md"])
        self.assertEqual("missing", status["tools/run.py"])
        self.assertEqual(b"# Edited by hand\n", (self.output / mc.TREE / "AGENTS.md").read_bytes())
        self.assertEqual({"AGENTS.md"}, self.copied())
        self.add("AGENTS.md", b"later edit\n")
        mc.restore_snapshot(self.repository, self.output, self.restored)
        self.assertFalse((self.restored / "tools/run.py").exists())
        self.assertEqual(b"# Edited by hand\n", (self.restored / "AGENTS.md").read_bytes())
        self.assertEqual(b"later edit\n", (self.installed / "AGENTS.md").read_bytes())
        self.assertFalse((self.restored / ".git").exists())

    def test_mode_only_change_and_dangling_link_round_trip_without_payload(self):
        path = self.installed / "tools/run.py"
        path.chmod(0o444 if os.name == "nt" else 0o751)
        link = self.installed / "AGENTS.md"
        link.unlink()
        self.make_link(link, "missing-target")

        mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        self.assertEqual(set(), self.copied())
        self.assert_restore(self.repository)
        self.assertEqual("missing-target", os.readlink(self.restored / "AGENTS.md"))
        self.assertEqual(stat.S_IMODE(path.stat().st_mode),
                         stat.S_IMODE((self.restored / "tools/run.py").stat().st_mode))

    def test_pins_are_independent_and_release_cannot_remove_a_replacement(self):
        first = mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        other = self.output.with_name("second")
        second = mc.copy_by_manifest(self.repository, "HEAD", self.installed, other)
        self.assertNotEqual(first["pin"], second["pin"])
        git(self.repository, "commit", "-q", "--allow-empty", "-m", "next")
        git(self.repository, "tag", "-f", "v1.0.0")
        git(self.repository, "update-ref", second["pin"], "HEAD")
        with self.assertRaises(mc.UnusableInput):
            mc.release_pin(self.repository, other)
        git(self.repository, "show-ref", "--verify", second["pin"])
        self.assert_restore(self.repository)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, mc.main(["--release-pin", str(self.output), "--repository", str(self.repository)]))
        refs = subprocess.check_output(["git", "-C", str(self.repository), "for-each-ref", "--format=%(refname)"])
        self.assertNotIn(first["pin"], refs.decode().splitlines())
        self.assertIn(second["pin"], refs.decode().splitlines())

    def test_missing_blob_before_capture_produces_a_self_contained_snapshot(self):
        self.remove_fixture_blob()
        report = mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        self.assertEqual("standalone", report["storage"])
        self.assertIn("fallback", report)
        self.assertEqual(set(TRACKED), self.copied())
        self.assert_restore(self.output / "no-repository")
        self.assertEqual(TRACKED["AGENTS.md"], (self.restored / "AGENTS.md").read_bytes())

    def test_repository_inside_the_replaced_tree_cannot_keep_a_pin(self):
        report = mc.copy_by_manifest(self.repository, "HEAD", self.repository, self.output)
        self.assertEqual("standalone", report["storage"])
        self.assertIn("inside", report["fallback"])
        self.assertEqual(set(TRACKED), self.copied())
        self.assert_restore(self.output / "no-repository")

    def test_hook_environment_cannot_redirect_a_pin(self):
        env = dict(os.environ, GIT_DIR=str(self.output / "not-git"),
                   GIT_OBJECT_DIRECTORY=str(self.output / "wrong-objects"))
        with patch.object(os, "environ", env):
            report = mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        git(self.repository, "show-ref", "--verify", report["pin"])
        self.assert_restore(self.repository)

    def test_rename_retries_a_windows_hold_without_rebuilding_the_tree(self):
        error = PermissionError("open file in directory")
        error.winerror = 5
        rename = Path.rename
        calls = []
        holds = 0

        def held_once(source, target):
            nonlocal holds
            self.assertEqual(holds, wait.call_count)
            calls.append((source, target))
            try:
                if len(calls) == 1:
                    raise error
                return rename(source, target)
            except PermissionError:
                holds += 1
                raise

        with patch.object(Path, "rename", held_once), patch.object(mc, "sleep", wraps=mc.sleep) as wait:
            mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        self.assertEqual(holds, wait.call_count)
        self.assertEqual([(calls[0][0], self.output.resolve())] * (holds + 1), calls)
        self.assert_restore(self.repository)

    def test_retry_never_replaces_an_output_that_appears_while_waiting(self):
        error = PermissionError("sharing violation")
        error.winerror = 32
        with patch.object(Path, "rename", side_effect=error) as rename, \
                patch.object(mc, "sleep", side_effect=lambda _: self.output.mkdir()):
            with self.assertRaisesRegex(mc.UnusableInput, "output already exists"):
                mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        rename.assert_called_once()
        self.assertEqual([], list(self.output.iterdir()))
        refs = subprocess.check_output(["git", "-C", str(self.repository), "for-each-ref", "refs/assay/"])
        self.assertEqual(b"", refs)

    def test_unrelated_permission_error_is_immediate(self):
        with patch.object(Path, "rename", side_effect=PermissionError("not a Windows hold")), \
                patch.object(mc, "sleep") as wait:
            with self.assertRaisesRegex(PermissionError, "not a Windows hold"):
                with mc.new_directory(self.output, self.installed):
                    pass
        wait.assert_not_called()

    def test_failed_publication_leaves_no_ref_or_tree(self):
        error = PermissionError("blocked publication")
        error.winerror = 5
        with patch.object(Path, "rename", side_effect=error), patch.object(mc, "sleep") as wait:
            with self.assertRaises(PermissionError) as caught:
                mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        self.assertIs(error, caught.exception)
        self.assertGreater(wait.call_count, 0)
        self.assertLessEqual(sum(call.args[0] for call in wait.call_args_list), 1.0)
        refs = subprocess.check_output(["git", "-C", str(self.repository), "for-each-ref", "refs/assay/"])
        self.assertEqual(b"", refs)
        self.assertFalse(self.output.exists())

    def test_directory_link_in_place_of_a_package_is_never_followed(self):
        linked = self.installed.parent / "linked-install"
        shutil.copytree(self.installed, linked, ignore=shutil.ignore_patterns("skills"))
        package = linked / "skills"
        outside = self.installed / "skills"
        self.make_link(package, outside, directory=True)
        self.assertTrue(package.samefile(outside))
        with self.assertRaisesRegex(mc.UnusableInput, "linked directory"):
            mc.copy_by_manifest(self.repository, "HEAD", linked, self.output)
        self.assertFalse(self.output.exists())

    def test_missing_blob_after_capture_stops_before_publishing_a_tree(self):
        mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        self.remove_fixture_blob()
        self.assert_restore(self.repository, expected=2)
        self.assertFalse(self.restored.exists())

    def test_old_full_copy_needs_no_repository(self):
        # A pre-versioned manifest has neither a storage field nor per-file permissions.
        data = b"old local bytes\n"
        saved = self.output / "tree/AGENTS.md"
        saved.parent.mkdir(parents=True)
        saved.write_bytes(data)
        old = {"revision": "b" * 40, "files": [
            {"path": "AGENTS.md", "status": "changed", "expected": "c" * 40,
             "actual": hashlib.sha1(b"blob 16\0" + data).hexdigest()},
            {"path": "tools/run.py", "status": "missing", "expected": "a" * 40}],
            "links": {}, "unlisted": []}
        (self.output / "manifest.json").write_text(json.dumps(old), "utf-8")
        self.assert_restore(self.output / "no-repository")
        self.assertEqual(data, (self.restored / "AGENTS.md").read_bytes())
        self.assertFalse((self.restored / "tools/run.py").exists())

    def test_bad_payload_and_unsafe_manifest_never_publish_or_overwrite(self):
        self.add("tools/run.py", b"different")
        report = mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output, standalone=True)
        saved = self.output / "tree/tools/run.py"
        saved.write_bytes(b"corrupt")
        self.assert_restore(self.repository, expected=2)
        self.assertFalse(self.restored.exists())
        saved.write_bytes(b"different")
        report["links"]["../escape"] = "elsewhere"
        (self.output / "manifest.json").write_text(json.dumps(report), "utf-8")
        self.assert_restore(self.repository, expected=2)
        self.assertFalse(os.path.lexists(self.output.parent / "escape"))
        self.assertFalse(self.restored.exists())

    def test_existing_restore_destination_keeps_its_local_edits(self):
        mc.copy_by_manifest(self.repository, "HEAD", self.installed, self.output)
        self.restored = self.installed
        self.add("AGENTS.md", b"intervening edit")
        self.assert_restore(self.repository, expected=2)
        self.assertEqual(b"intervening edit", (self.installed / "AGENTS.md").read_bytes())

    def test_unusable_inputs_are_refused_with_their_own_exit_code(self):
        cases = {
            "unknown revision": ["--revision", "v9.9.9", "--source", str(self.installed)],
            "missing tree": ["--revision", "v1.0.0", "--source", str(self.installed.parent / "absent")],
            "output inside the tree": ["--revision", "v1.0.0", "--source", str(self.installed),
                                       "--output", str(self.installed / "snapshot")],
        }
        for label, arguments in cases.items():
            with self.subTest(label), contextlib.redirect_stderr(io.StringIO()) as error:
                if "--output" not in arguments:
                    arguments = [*arguments, "--output", str(self.output)]
                self.assertEqual(2, mc.main([*arguments, "--repository", str(self.repository)]))
                self.assertTrue(error.getvalue().startswith("manifest copy: "))
        self.assertFalse(self.output.exists())
        self.assertFalse((self.installed / "snapshot").exists())

    def test_an_existing_output_is_never_written_into(self):
        self.output.mkdir()
        (self.output / "kept.txt").write_bytes(b"kept\n")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, mc.main(["--revision", "v1.0.0", "--source", str(self.installed),
                                         "--output", str(self.output), "--repository", str(self.repository)]))
        self.assertEqual(["kept.txt"], [path.name for path in self.output.iterdir()])

    def test_the_command_line_writes_the_snapshot_and_a_one_line_summary(self):
        self.add(".git/HEAD")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, mc.main(["--revision", "v1.0.0", "--source", str(self.installed),
                                         "--output", str(self.output), "--repository", str(self.repository)]))
        line = output.getvalue().strip()
        self.assertEqual(1, len(line.splitlines()))
        self.assertIn("4 same", line)
        self.assertIn("1 unlisted paths (1 files) not copied", line)


if __name__ == "__main__":
    unittest.main()
