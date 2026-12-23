"""Acceptance regressions from PR4's recorded live and Windows failures."""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from test_benchmark_router import SCRIPTS, request
from route_evidence.core import EvidenceError
from route_evidence.processes import ProcessScope
from route_evidence.providers import SOURCES, table_snapshot

FIXTURE = Path(__file__).parent / "fixtures" / "cursorbench-responsive.html"


class CursorAcquisitionTests(unittest.TestCase):
    def test_responsive_publisher_headers_preserve_expense(self):
        snapshot = table_snapshot(SOURCES["cursorbench"], FIXTURE.read_text(encoding="utf-8"))
        observed = snapshot["rows"][0]
        self.assertEqual((observed["cost_usd"], observed["reported_tokens"], observed["steps"]),
                         (17.28, 117236, 128))
        self.assertIsNone(observed["total_tokens"])
        self.assertIsNone(observed["output_tokens"])

    def test_missing_expected_column_is_schema_failure(self):
        body = FIXTURE.read_text(encoding="utf-8")
        for label in ("Cost", "Tokens", "Steps"):
            with self.subTest(label=label), self.assertRaisesRegex(EvidenceError, "columns"):
                table_snapshot(SOURCES["cursorbench"], body.replace(label, "Changed"))

    def test_published_unknown_expense_remains_null(self):
        body = FIXTURE.read_text(encoding="utf-8").replace("$17.28", "—")
        observed = table_snapshot(SOURCES["cursorbench"], body)["rows"][0]
        self.assertIsNone(observed["cost_usd"])
        self.assertEqual(observed["steps"], 128)


class CLIRequestTests(unittest.TestCase):
    def test_external_request_cannot_supply_an_internal_result(self):
        with tempfile.TemporaryDirectory() as temp:
            prefix = [sys.executable, "-B", str(SCRIPTS / "benchmark_router.py"),
                      "--cache-dir", temp, "--offline", "context", "--request"]
            for value in ({"schema_version": 2, "tasks": [], "inventory": []},
                          {**request(), "data_status": "ready"}, None, 17, "status", []):
                for source in ("stdin", "file"):
                    with self.subTest(value=value, source=source):
                        text = json.dumps(value)
                        path = Path(temp) / "request.json"
                        path.write_text(text, encoding="utf-8")
                        result = subprocess.run([*prefix, "-" if source == "stdin" else str(path)],
                                                input=text if source == "stdin" else None,
                                                capture_output=True, text=True, timeout=10)
                        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                        self.assertEqual(json.loads(result.stdout)["status"], "error")
                        self.assertNotIn("Traceback", result.stderr)
            valid = subprocess.run([*prefix, "-"], input=json.dumps(request()),
                                   capture_output=True, text=True, timeout=10)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertEqual(json.loads(valid.stdout)["data_status"], "offline")


def is_running(pid):
    if os.name != "nt":
        # Popen and kill use the current PID namespace. A mounted procfs may
        # instead expose an ancestor namespace with unrelated numeric PIDs.
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        stat = Path(f"/proc/{pid}/stat")
        try:
            proc_self_pid = int(Path("/proc/self/stat").read_text().split()[0])
            if proc_self_pid != os.getpid():
                return True  # A live syscall result cannot use foreign proc state.
            return stat.read_text().split()[2] != "Z"
        except (FileNotFoundError, ProcessLookupError):
            # Reaped between the lookup and the read: the entry can vanish
            # mid-call, so its absence is an answer rather than an error.
            # Linux reports it as ENOENT when the open loses that race and as
            # ESRCH when the read loses it, after the open already succeeded.
            pass
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        if ctypes.get_last_error() == 87:
            return False
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        status = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(status)):
            raise ctypes.WinError(ctypes.get_last_error())
        return status.value == 259
    finally:
        kernel.CloseHandle(handle)


# Starting an interpreter has no useful upper bound on a loaded machine. Tests wait
# for the start itself; HANG_LIMIT only ends a run that would never get there, and
# a descendant sleeps past it, so one that nobody stopped is still running then.
HANG_LIMIT = 30
SLEEPER = f"import time; time.sleep({4 * HANG_LIMIT})"
DESCENDANT = f"[sys.executable,'-B','-S','-c','{SLEEPER}']"


def written_pid(pidfile):
    """The PID in the file, or None until the whole number and its newline are there."""
    try:
        text = pidfile.read_text(encoding="ascii")
    except (FileNotFoundError, PermissionError):
        return None
    return int(text) if text.endswith("\n") else None


def wait_until(ready):
    until = time.monotonic() + HANG_LIMIT
    while not ready() and time.monotonic() < until:
        time.sleep(.01)
    return bool(ready())


def deadline_starts_when(ready):
    """Start the scope's deadline once the worker is ready(process), not at its launch.

    A deadline that also covers the worker's start may expire before there is a
    descendant to own. Only the beginning of the countdown moves: the expiry and
    everything the scope does about it are real.
    """
    class ReadyFirst(subprocess.Popen):
        launched = False

        def communicate(self, input=None, timeout=None):
            if not self.launched:
                self.launched = True
                try:
                    return super().communicate(input, timeout=.01)  # Delivers the input.
                except subprocess.TimeoutExpired:
                    wait_until(lambda: ready(self))
            return super().communicate(timeout=timeout)

    return patch("subprocess.Popen", ReadyFirst)


def descendant_at_deadline(case, argv, pidfile, seconds):
    """Run argv, whose child writes its PID and outlives it, into the deadline; that child's PID."""
    started = time.monotonic()
    with deadline_starts_when(lambda parent: written_pid(pidfile) and parent.poll() is not None):
        with case.assertRaisesRegex(EvidenceError, "deadline"):
            ProcessScope(seconds).run(argv)
    # A scope that missed the descendant returns only once its sleep is over.
    case.assertLess(time.monotonic() - started, 2 * HANG_LIMIT)
    pid = written_pid(pidfile)
    case.assertIsNotNone(pid, "worker did not reach readiness")
    return pid


def stops_within(pid, seconds=10):
    """A group kill is queued, not synchronous: allow the member a bounded moment
    to die. A missed kill still fails, because every fixture sleeps far longer."""
    until = time.monotonic() + seconds
    while is_running(pid) and time.monotonic() < until:
        time.sleep(.01)
    return not is_running(pid)


@unittest.skipIf(os.name == "nt", "POSIX /proc probe")
class ProcessProbeTests(unittest.TestCase):
    """The probe above decides the ownership tests below, so a process that
    disappears while it is being observed must answer it rather than raise."""

    def test_an_entry_vanishing_mid_call_answers_instead_of_raising(self):
        own_stat = "11 (python3) R 1 11 11 0 -1"
        for error in (FileNotFoundError(2, "No such file or directory"),
                      ProcessLookupError(3, "No such process")):
            with (
                self.subTest(errno=error.errno),
                patch.object(os, "getpid", return_value=11),
                patch.object(Path, "read_text", side_effect=[own_stat, error]),
                patch.object(os, "kill", side_effect=[None, ProcessLookupError(3, "gone")]),
            ):
                self.assertFalse(is_running(4242))

    def test_a_readable_entry_still_separates_live_from_zombie(self):
        own_stat = "11 (python3) R 1 11 11 0 -1"
        line = "4242 (python3) {} 1 4242 4242 0 -1"
        for state, expected in (("R", True), ("S", True), ("Z", False)):
            with (
                self.subTest(state=state),
                patch.object(os, "getpid", return_value=11),
                patch.object(os, "kill", return_value=None),
                patch.object(Path, "read_text", side_effect=[own_stat, line.format(state)]),
            ):
                self.assertIs(is_running(4242), expected)

    def test_nonexistent_namespace_pid_wins_over_foreign_live_proc(self):
        with (
            patch.object(os, "kill", side_effect=ProcessLookupError(3, "gone")),
            patch.object(Path, "read_text",
                         return_value="4242 (foreign) S 1 4242 4242 0 -1") as proc_read,
        ):
            self.assertFalse(is_running(4242))
            proc_read.assert_not_called()

    def test_live_namespace_pid_ignores_foreign_zombie_proc(self):
        with (
            patch.object(os, "getpid", return_value=11),
            patch.object(os, "kill", return_value=None),
            patch.object(Path, "read_text", side_effect=[
                "90011 (python3) R 1 90011 90011 0 -1",
                "4242 (foreign) Z 1 4242 4242 0 -1",
            ]) as proc_read,
        ):
            self.assertTrue(is_running(4242))
            self.assertEqual(proc_read.call_count, 1)


class ProcessOwnershipTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows job assignment contract")
    def test_failed_assignment_never_starts_target(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "started"
            code = "import sys; from pathlib import Path; Path(sys.argv[1]).touch()"
            with patch("route_evidence.windows_job.Job.assign", side_effect=OSError("assignment denied")):
                with self.assertRaisesRegex(OSError, "assignment denied"):
                    ProcessScope(HANG_LIMIT).run([sys.executable, "-c", code, str(marker)])
            self.assertFalse(marker.exists())

    @unittest.skipUnless(os.name == "nt", "Windows kill-on-close contract")
    def test_success_closes_job_and_reaps_detached_output_descendant(self):
        code = ("import subprocess,sys; "
                f"p=subprocess.Popen({DESCENDANT}, "
                "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); "
                "print(p.pid)")
        pid = int(ProcessScope(HANG_LIMIT).run([sys.executable, "-B", "-S", "-c", code]))
        self.assertTrue(stops_within(pid))

    def test_deadline_owns_descendant_after_direct_parent_exit(self):
        # The worker starts later than the whole deadline, as it does on a loaded machine.
        deadline = .3
        with tempfile.TemporaryDirectory() as temp:
            pidfile = Path(temp) / "descendant.pid"
            code = (f"import subprocess,sys,time; from pathlib import Path; time.sleep({3 * deadline}); "
                    f"p=subprocess.Popen({DESCENDANT}); "
                    "Path(sys.argv[1]).write_text(str(p.pid)+'\\n')")
            pid = descendant_at_deadline(self, [sys.executable, "-B", "-S", "-c", code, str(pidfile)],
                                         pidfile, deadline)
            self.assertTrue(stops_within(pid), "owned descendant still running")

    def test_cancel_after_parent_exit_preserves_unrelated_process(self):
        with tempfile.TemporaryDirectory() as temp:
            pidfile = Path(temp) / "descendant.pid"
            code = ("import subprocess,sys; from pathlib import Path; "
                    f"p=subprocess.Popen({DESCENDANT}); "
                    "Path(sys.argv[1]).write_text(str(p.pid)+'\\n')")
            unrelated = subprocess.Popen([sys.executable, "-B", "-S", "-c", SLEEPER],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            scope = ProcessScope(3 * HANG_LIMIT)
            try:
                with ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(scope.run, [sys.executable, "-B", "-S", "-c", code, str(pidfile)])
                    try:
                        self.assertTrue(wait_until(lambda: written_pid(pidfile)), "worker did not reach readiness")
                        self.assertTrue(wait_until(lambda: all(process.poll() is not None
                                                               for process in tuple(scope._processes))),
                                        "direct parent did not exit")
                        self.assertFalse(future.done(), "the living descendant must still hold the scope")
                    finally:
                        scope.cancel()
                    with self.assertRaises(EvidenceError):
                        future.result(timeout=10)
                    self.assertTrue(stops_within(written_pid(pidfile)))
                self.assertIsNone(unrelated.poll())
            finally:
                scope.cancel()
                unrelated.terminate()
                unrelated.wait(timeout=HANG_LIMIT)

    def test_process_protocol_preserves_binary_stdin_and_stdout(self):
        payload = b"\x00\r\n\x1a\xffpayload"
        code = "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"
        scope = ProcessScope(HANG_LIMIT)
        try:
            self.assertEqual(scope.run([sys.executable, "-B", "-c", code], payload), payload)
        finally:
            scope.cancel()
