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
        self.assertEqual(restore(self.log)["note"], "")

    def test_invalid_observations_never_count_as_success(self):
        path = self.log.with_name("incomplete")
        for value in (None, 1234, "false", 1):
            path.write_text("")
            request = {"id": "t", "version": "v1"}
            record(path, kind="test", **request)
            record(path, kind="result", ok=True, expected=value, actual=value, **request)
            with self.assertRaises(ValueError):
                restore(path)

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

    def test_bad_identifiers_do_not_create_facts(self):
        path = self.log.with_name("bad-id")
        for key in (None, True, 1, "", " "):
            path.write_text("")
            record(path, kind="test", id=key, version="v1")
            with self.assertRaisesRegex(ValueError, "调用编号"):
                restore(path)

    def test_unconfirmed_write_does_not_promote_a_version(self):
        for confirmed, version in ((False, "v2"), (1, "v2"), (True, " "), (True, "v1")):
            path = self.log.with_name("unconfirmed")
            path.write_text("")
            record(path, kind="write", id="patch", version="v1")
            record(
                path,
                kind="receipt",
                id="patch",
                version="v1",
                confirmed=confirmed,
                new_version=version,
            )
            with self.assertRaisesRegex(ValueError, "尚未确认"):
                restore(path)

    def test_new_version_needs_fresh_evidence(self):
        record(self.log, kind="write", id="patch", version="v1")
        record(
            self.log, kind="receipt", id="patch", version="v1", new_version="v2", confirmed=True
        )
        record(self.log, kind="test", id="test-002", version="v2")
        self.assertIsNone(restore(self.log)["fact"])
        record(
            self.log,
            kind="result",
            id="test-002",
            version="v2",
            ok=True,
            expected=False,
            actual=False,
        )
        fact = restore(self.log)["fact"]
        self.assertEqual((fact["version"], fact["source"]), ("v2", "test-002"))
        self.assertTrue(fact["assertion_passed"])
