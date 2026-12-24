import tempfile
import unittest
from pathlib import Path

from memory import fixture, record, restore


class Memory(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.log = Path(folder.name) / "events"
        fixture(self.log)

    def test_proposal_is_not_a_receipt(self):
        state = restore(self.log)
        self.assertTrue(state["fact"]["tool_ok"])
        self.assertFalse(state["fact"]["assertion_passed"])
        self.assertEqual(state["version"], "v1")

    def test_unknown_write(self):
        record(self.log, kind="write", id="patch", version="v1")
        self.assertEqual(restore(self.log)["pending"], ("write", "patch"))
        record(
            self.log, kind="receipt", id="patch", version="v1", new_version="v2", confirmed=True
        )
        self.assertEqual(restore(self.log)["version"], "v2")
        self.assertIsNone(restore(self.log)["fact"])

    def test_missing_request(self):
        record(self.log, kind="receipt", version="v1", id="unexpected")
        with self.assertRaisesRegex(ValueError, "没有对应"):
            restore(self.log)

    def test_stale_result(self):
        record(self.log, kind="test", version="v0", id="a")
        with self.assertRaisesRegex(ValueError, "旧版本"):
            restore(self.log)

    def test_export(self):
        import json

        self.assertEqual(
            restore(self.log)["fact"],
            json.loads(Path(__file__).with_name("fact.json").read_text()),
        )
