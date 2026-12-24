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
        """测试工具执行成功，也记录了修复建议，重启后能标记为修好吗？

        恢复日志后工具状态为成功，业务断言仍失败，版本仍是 v1。
        没有已确认的写入回执，修复建议不能改变当前事实。
        """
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
