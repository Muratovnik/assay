import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "skills/route-subagents/scripts"))
from runtime import patches
from runtime.ui_events import edits


def command(body):
    return {"command": "*** Begin Patch\n" + body + "\n*** End Patch"}


SUCCESS = "Success. Updated the following files:\n"
MIXED = command("*** Update File: test one.py\n@@\n keep\n-before\n+after\n"
                "*** Delete File: gone.py\n*** Add File: app.html\n+<button>Go</button>")
RECEIPT = SUCCESS + "A app.html\nM test one.py\nD gone.py\n"


class PatchTests(unittest.TestCase):
    def test_request_and_confirmed_receipt_distinguish_all_operations(self):
        expected = (patches.Change("Update", "test one.py", "before", "after", "keep", True),
                    patches.Change("Delete", "gone.py"),
                    patches.Change("Add", "app.html", new="<button>Go</button>"))
        self.assertEqual(expected, patches.requested(MIXED))
        wrapped = "Chunk ID: a-b\nWall time: 0.3 seconds\nProcess exited with code 0\nFinal output:\n" + RECEIPT
        for result in (RECEIPT, wrapped, json.dumps({"metadata": {"exit_code": 0}, "output": wrapped})):
            self.assertEqual(expected, patches.changes(MIXED, result))

    def test_rejection_overrides_output(self):
        for refusal in ({"exit_code": 1}, {"exitCode": False}, {"error": "failed"},
                        {"success": False}, {"cancelled": True}, {"status": "aborted"},
                        {"isError": True}, {"interrupted": True}):
            for fields in (refusal, {"metadata": refusal}):
                result = {"output": RECEIPT, **fields}
                with self.subTest(fields=fields):
                    self.assertEqual((), patches.changes(MIXED, result))
                    self.assertEqual((), patches.changes(MIXED, json.dumps(result)))
        for result in (None, {"metadata": None, "output": RECEIPT},
                       '{"output":"failed","output":' + json.dumps(RECEIPT) + '}',
                       "Exit code: 1\nWall time: 0.1 seconds\nOutput:\n" + RECEIPT):
            self.assertEqual((), patches.changes(MIXED, result))

    def test_only_consistent_result_fields_count(self):
        self.assertEqual(patches.requested(MIXED), patches.changes(MIXED, {"output": RECEIPT, "stdout": RECEIPT}))
        for data in ({"stdout": "Failed: no change"}, {"metadata": {"stdout": ""}},
                     {"metadata": {"output": "unknown"}}):
            self.assertEqual((), patches.changes(MIXED, {"output": RECEIPT, **data}))

    def test_line_preservation_is_local_and_ordered(self):
        for body, loss in (("+one", False), ("-one\n+one\n+two", False),
                           ("-one\n-one\n+one", True), ("-one\n@@ next\n+one", True),
                           ("-one\n stable\n+one", True), ("-one\n+one\n stable\n+two", False),
                           ("-one\n-two\n+two\n+one", True), ("-one\n*** End of File", True)):
            with self.subTest(body=body):
                data = command("*** Update File: a.py\n@@\n" + body)
                change, = patches.changes(data, SUCCESS + "M a.py")
                self.assertIs(loss, change.loses_lines)

    def test_unsupported_or_ambiguous_request_is_not_a_prediction(self):
        for body in ("*** Update File: a.py\n*** Move to: b.py\n@@\n-old\n+new",
                     "*** Delete File: a.py\n*** Add File: ./a.py\n+new",
                     "*** Add File: a.py\n-old", "*** Delete File: a.py\n+new",
                     "*** Update File: a.py\n@@\n-old\n*** Unknown"):
            self.assertEqual((), patches.requested(command(body)))

    def test_ui_needs_complete_unambiguous_confirmation(self):
        self.assertEqual({"surface"}, edits("codex", "apply_patch", MIXED, RECEIPT))
        for result in (SUCCESS + "A app.html", RECEIPT + "A app.html\n",
                       RECEIPT.replace("D gone", "M gone"), RECEIPT.replace("test one", "other"),
                       RECEIPT + "failed\n", "a message\n" + RECEIPT):
            with self.subTest(result=result):
                self.assertEqual(set(), edits("codex", "apply_patch", MIXED, result))
