import asyncio
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import tempfile
import sys
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, Mock, patch

import check_codex_hooks as check


class CodexHookCheck(unittest.TestCase):
    def setUp(self):
        self.cwd = Path.cwd().resolve()
        source = self.cwd / "private" / "hooks/codex.json"
        manifest = json.loads(check.MANIFEST.read_text(encoding="utf-8"))
        command = manifest["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        self.hooks = [
            dict(pluginId="assay@assay", source="plugin", sourcePath=str(source),
                 enabled=True, trustStatus="trusted", eventName=name, matcher=matcher,
                 timeoutSec=timeout, handlerType="command", command=command, **{"async": False})
            for name, matcher, timeout in [
                ("preToolUse", ".*", 5), ("userPromptSubmit", None, 5),
                ("postToolUse", "^(apply_patch|Bash|exec_command)$", 5), ("stop", None, 5),
                ("postCompact", None, 5), ("sessionStart", "^(startup|resume|clear|compact)$", 5),
                ("sessionEnd", None, 3), ("subagentStart", ".*", 5), ("subagentStop", ".*", 5),
            ]
        ]
        self.entry = dict(cwd=str(self.cwd), hooks=self.hooks, warnings=[], errors=[])
        self.frames = [
            {"id": 1, "result": {"userAgent": "private"}},
            {"method": "warning", "params": {"message": "private"}},
            {"id": 2, "result": {"data": [self.entry]}},
        ]

    def run_check(self, code, *args, hang=False, expected_path=None):
        process = Mock(returncode=None)
        process.stdout.read = AsyncMock(return_value=b"")
        process.stdin.wait_closed = AsyncMock()
        process.wait = AsyncMock(side_effect=[TimeoutError(), 0] if hang else [0])
        replies = iter((frame if isinstance(frame, bytes) else json.dumps(frame).encode()) + b"\n"
                       for frame in self.frames)
        async def receive():
            if hang:
                if process.stdin.close.called:
                    return b""
                await asyncio.Event().wait()
            return next(replies, b"")

        process.stdout.readline = AsyncMock(side_effect=receive)
        output = StringIO()
        with (
            patch.object(asyncio, "create_subprocess_exec", return_value=process) as start,
            patch.object(check.shutil, "which", return_value="local executable.exe"),
            redirect_stdout(output), redirect_stderr(output),
        ):
            self.assertEqual(check.main(args), code)
        process.stdin.close.assert_called_once_with()
        if hang:
            process.kill.assert_called_once_with()
            self.assertEqual(process.wait.await_count, 2)
        else:
            process.kill.assert_not_called()
            process.wait.assert_awaited_once()
        text = output.getvalue()
        if expected_path is not None:
            self.assertEqual(text, f"{expected_path}\n")
        else:
            self.assertNotIn("private", text)
            self.assertNotIn("runpy", text)
            self.assertNotIn(str(self.cwd), text)
        self.sent = [json.loads(call.args[0]) for call in process.stdin.write.call_args_list]
        self.start = start
        return text

    def test_only_inventory_rpc_and_no_execution_claim(self):
        self.hooks.append(dict(self.hooks[0], pluginId="other", command="private", enabled=False))
        with patch.object(check.sys, "platform", "win32"):
            output = self.run_check(0, "--codex", "local executable", "--cwd", ".")
        self.assertIn("Execution was not tested", output)
        self.assertEqual(self.start.call_args.args, (str(self.cwd / "local executable.exe"), "app-server"))
        self.assertEqual(self.start.call_args.kwargs["stderr"], asyncio.subprocess.DEVNULL)
        self.assertEqual([msg["method"] for msg in self.sent], ["initialize", "initialized", "hooks/list"])
        self.assertEqual(self.sent[0]["params"]["capabilities"], {"experimentalApi": True})
        self.assertEqual(self.sent[2]["params"], {"cwds": [str(self.cwd)]})

    def test_skill_path_tracks_the_reported_plugin_across_updates(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory).resolve()

            def install(version):
                root = cache / version
                manifest = root / "hooks/codex.json"
                manifest.parent.mkdir(parents=True)
                manifest.write_bytes(check.MANIFEST.read_bytes())
                skill = root / "skills/code-change/SKILL.md"
                skill.parent.mkdir(parents=True)
                skill.write_text(version)
                return str(manifest), skill

            decoy, _ = install("9.0")
            self.hooks.append(dict(self.hooks[0], pluginId="other", sourcePath=decoy))
            for version in ("1.0", "1.1", "1.2"):
                source, skill = install(version)
                for hook in self.hooks[:-1]:
                    hook["sourcePath"] = source
                self.run_check(0, "--skill-path", "code-change", expected_path=skill)
                self.assertNotIn("SKILL.md", self.run_check(2, "--skill-path", "../code-change"))
                skill.unlink()
                self.assertNotIn("SKILL.md", self.run_check(2, "--skill-path", "code-change"))

            self.hooks[0]["sourcePath"] = decoy
            self.assertIn("multiple Assay manifests", self.run_check(1, "--skill-path", "code-change"))
            self.hooks[0].update(sourcePath=source, trustStatus="untrusted")
            self.assertIn("untrusted", self.run_check(1, "--skill-path", "code-change"))

    def test_child_exit_and_pipes_after_reply(self):
        child = """
import sys
input()
print('{"id":1,"result":{"userAgent":"synthetic"}}', flush=True)
input()
input()
print('{"id":2,"result":{"data":[]}}', flush=True)
assert not sys.stdin.read()
print('{"method":"warning","params":{"message":"private"}}')
sys.exit(int(sys.argv[1]))
"""
        launch = asyncio.create_subprocess_exec

        async def substitute(*args, **kwargs):
            nonlocal process
            process = await launch(sys.executable, "-I", "-B", "-c", child, str(code), **kwargs)
            return process

        for code in (0, 7):
            process = None
            with self.subTest(code=code), patch.object(asyncio, "create_subprocess_exec", substitute):
                answer, problem = asyncio.run(check.query(sys.executable, self.cwd))
                self.assertEqual(answer, {"data": []})
                self.assertEqual(problem, "app-server exited with an error" if code else None)
                self.assertEqual(process.returncode, code)
                self.assertTrue(process.stdout.at_eof())
                self.assertTrue(process.stdin.is_closing())

    def run_child(self, child):
        """Check hooks through a real child process. Return the exit code, the output and the process."""
        launch = asyncio.create_subprocess_exec
        started = []

        async def substitute(*args, **kwargs):
            started.append(await launch(sys.executable, "-I", "-B", "-c", child,
                                        json.dumps(self.frames[-1]), **kwargs))
            return started[-1]

        output = StringIO()
        with (patch.object(asyncio, "create_subprocess_exec", substitute),
              redirect_stdout(output), redirect_stderr(output)):
            code = check.main(["--codex", sys.executable])
        process, = started
        self.assertNotIn("private", output.getvalue())
        return code, output.getvalue(), process

    ANSWER = """
import sys, time
input()
print('{"id":1,"result":{"userAgent":"synthetic"}}', flush=True)
input()
input()
print(sys.argv[1], flush=True)
sys.stdin.read()
"""

    def test_slow_exit_after_the_answer_keeps_the_result(self):
        # Longer than the 2 seconds a process without an answer gets.
        code, output, process = self.run_child(self.ANSWER + "time.sleep(2.5)")
        self.assertEqual(code, 0, output)
        self.assertEqual(process.returncode, 0)

    def test_failed_exit_after_the_answer_is_not_reported_as_a_missing_answer(self):
        self.hooks[0]["trustStatus"] = "untrusted"
        with patch.object(check, "TIMEOUT", 1):
            code, output, process = self.run_child(self.ANSWER + "time.sleep(60)")
        self.assertEqual(code, 2)
        self.assertIn("answered hooks/list, but app-server did not exit within 1 seconds", output)
        self.assertIn("preToolUse untrusted", output)
        self.assertIsNotNone(process.returncode)

        self.hooks[0]["trustStatus"] = "trusted"
        code, output, _ = self.run_child(self.ANSWER + "sys.exit(7)")
        self.assertEqual(code, 2)
        self.assertIn("answered hooks/list, but app-server exited with an error", output)
        self.assertNotIn("Execution was not tested", output)

    def test_missing_answer_names_the_request_and_stops_the_process(self):
        silent = self.ANSWER.replace("print(sys.argv[1], flush=True)", "")
        late = silent + "print(sys.argv[1], flush=True)"
        for child, method in (("import time; time.sleep(60)", "initialize"),
                              (silent + "time.sleep(60)", "hooks/list"), (late, "hooks/list")):
            with self.subTest(method=method, late=child is late), patch.object(check, "TIMEOUT", 1):
                code, output, process = self.run_child(child)
                self.assertEqual(code, 2)
                self.assertEqual(output, f"Codex app-server did not answer {method} within 1 seconds.\n")
                self.assertIsNotNone(process.returncode)

    def test_repeated_keys_and_invalid_paths(self):
        raw = json.dumps(self.frames[-1]).encode()
        for key, duplicate in ((b'"enabled": true', b'"enabled": false'),
                               (b'"errors": []', b'"errors": ["private"]')):
            with self.subTest(key=key):
                self.frames[-1] = raw.replace(key, duplicate + b", " + key, 1)
                self.run_check(2)
        self.frames[-1] = {"id": 2, "result": {"data": [self.entry]}}
        for hook in self.hooks:
            hook["sourcePath"] = hook["sourcePath"].replace("private", "private\0")
        self.run_check(2)

    def test_repeated_manifest_key(self):
        manifest = check.MANIFEST.read_text(encoding="utf-8")
        with patch.object(Path, "read_text", return_value='{"hooks": {},' + manifest[1:]):
            with self.assertRaises(ValueError):
                check.expected_hooks()

    def test_late_notification_and_contradictory_response(self):
        self.frames.append({"method": "warning", "params": {"message": "private"}})
        self.run_check(0)
        self.frames.append({"id": 2, "error": {"message": "private"}})
        self.run_check(2)

    def test_windows_refuses_shell_wrapper_before_launch(self):
        with (
            patch.object(check.sys, "platform", "win32"),
            patch.object(check.shutil, "which", return_value="codex.cmd"),
            patch.object(asyncio, "create_subprocess_exec") as start,
            redirect_stderr(StringIO()),
        ):
            self.assertEqual(check.main([]), 2)
            start.assert_not_called()

    def test_changed_declaration_or_state(self):
        original = self.hooks[0]
        for field, value in (("matcher", None), ("command", "private"), ("timeoutSec", 1),
                             ("async", True), ("enabled", False), ("trustStatus", "modified"),
                             ("trustStatus", "untrusted"), ("handlerType", "agent")):
            with self.subTest(field=field, value=value):
                self.hooks[0] = dict(original, **{field: value})
                self.assertIn("preToolUse", self.run_check(1))

    def test_changed_trust_warns_once_about_writes_during_inspection(self):
        for hook in self.hooks:
            hook["trustStatus"] = "modified"
        result = self.run_check(1)
        self.assertEqual(result.count("modified"), len(self.hooks))
        self.assertEqual(result.count(".git/index"), 1)
        self.assertIn("verify", result.lower())
        self.assertEqual([msg["method"] for msg in self.sent], ["initialize", "initialized", "hooks/list"])
        for hook in self.hooks:
            hook["trustStatus"] = "untrusted"
        self.assertNotIn(".git/index", self.run_check(1))

    def test_revision_adds_the_package_comparison_to_the_hook_result(self):
        package = self.cwd / "private"
        with patch.object(check, "tree_differences", return_value=("a" * 40, [])) as compare:
            self.assertIn("Installed files match aaaaaaaaaaaa.", self.run_check(0, "--revision", "v1"))
            compare.assert_called_once_with(check.ROOT, "v1", package)
            # Matching files do not restore trust.
            self.hooks[0]["trustStatus"] = "modified"
            output = self.run_check(1, "--revision", "v1")
            self.assertIn("Installed files match", output)
            self.assertIn("preToolUse modified", output)
            self.hooks[0]["trustStatus"] = "trusted"
            compare.return_value = ("a" * 40, [f"changed: {number}" for number in range(25)])
            output = self.run_check(1, "--revision", "v1")
            self.assertIn("changed: 19\nand 5 more\n", output)
            compare.side_effect = check.UnusableInput("unknown revision")
            self.assertIn("unknown revision", self.run_check(2, "--revision", "v1"))
            compare.reset_mock()
            self.hooks.clear()
            self.assertIn("preToolUse missing", self.run_check(2, "--revision", "v1"))
            compare.assert_not_called()

    def test_duplicate_and_foreign_replacement(self):
        self.hooks.append(self.hooks[0])
        self.assertIn("duplicated", self.run_check(1))
        self.hooks.pop()
        self.hooks[0]["pluginId"] = "assay@other"
        self.assertIn("preToolUse missing", self.run_check(1))
        self.hooks.clear()
        self.run_check(1)

    def test_incomplete_or_ambiguous_evidence(self):
        original = self.hooks[0]
        for change in ({"sourcePath": "hooks/codex.json"}, {"source": "project"},
                       {"enabled": 1}, {"trustStatus": "private"}, {"timeoutSec": True}):
            with self.subTest(change=change):
                self.hooks[0] = dict(original, **change)
                self.run_check(2)
        self.hooks[0] = original
        self.entry["cwd"] = str(self.cwd / "other")
        self.run_check(2)
        self.entry["cwd"] = str(self.cwd)
        self.entry["errors"] = [{"message": "private"}]
        self.run_check(2)
        self.entry["errors"] = []
        del original["command"]
        self.run_check(2)

    def test_unsupported_protocol_and_timeout(self):
        self.frames[-1] = {"id": 2, "error": {"message": "private"}}
        self.run_check(2)
        self.frames[0] = {"id": 2, "result": {}}
        self.run_check(2)
        self.assertEqual(len(self.sent), 1)
        with patch.object(check, "TIMEOUT", 0):
            self.assertIn("did not answer initialize", self.run_check(2, hang=True))


if __name__ == "__main__":
    unittest.main()
