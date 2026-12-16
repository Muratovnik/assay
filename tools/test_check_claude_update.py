from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

import check_claude_update as check


class ClaudeUpdate(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.before = Path(directory.name) / "before"
        self.after = Path(directory.name) / "after"
        self.peer = [{"scope": "user"}, {"entryDeclarations": {"strict": True, "relativeSource": "private"}}]
        self.plugins = {"assay@assay": [{"version": "1"}], "peer@test": self.peer}
        self.registry = {"version": 2, "plugins": self.plugins}
        self.before.write_text(json.dumps(self.registry))
        self.plugins["assay@assay"][0]["version"] = "2"

    def compare(self, code, payload=None):
        self.after.write_text(payload if payload is not None else json.dumps(self.registry))
        original = self.after.read_bytes()
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(check.main([str(self.before), str(self.after)]), code)
        self.assertEqual(self.after.read_bytes(), original)
        self.assertNotIn("private", output.getvalue())
        return output.getvalue()

    def test_only_assay_may_change(self):
        self.compare(0)
        del self.peer[1]["entryDeclarations"]
        self.assertIn('removed ["plugins"]["peer@test"][1]["entryDeclarations"]', self.compare(1))

    def test_changes_beyond_missing_fields(self):
        self.peer[1]["entryDeclarations"]["strict"] = 1
        self.plugins["new@test"] = [{}]
        self.registry["metadata"] = {}
        output = self.compare(1)
        for key in ("strict", "new@test", "metadata"):
            self.assertIn(key, output)

    def test_unusable_snapshot(self):
        self.compare(2, '{"version": 2, "plugins": {}, "plugins": {"assay@assay": [{}]}}')
        del self.plugins["assay@assay"]
        self.compare(2)
