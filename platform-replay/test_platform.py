import unittest

from run import Decision, Platform, grounded


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.app = Platform()
        self.run_record = self.app.execute("demo", "A", "ops", 1, Decision(30, 1))

    def test_match_but_wrong(self):
        """同一份轨迹能完全重放，为什么还要复核答案？

        先让回放返回 match，再核对原答案得到 unsupported。
        把回答改成 10 分钟并切换引用编号，分别观察越界、支持和无依据。
        """
        self.assertEqual(self.app.replay(self.run_record, "A", "ops", 1), "match")
        self.assertEqual(grounded(self.run_record), "unsupported")
        for i, status in [
            (0, "invalid_citation"),
            (1, "supported"),
            (2, "unsupported"),
            (3, "invalid_citation"),
        ]:
            row = self.app.execute("sample", "A", "ops", 1, Decision(10, i))
            self.assertEqual(grounded(row), status)

    def test_budget_and_version(self):
        for options, error, reason in [
            (("A", "ops", 0), ValueError, "BUDGET_EXCEEDED"),
            (("A", "ops", None), ValueError, "BUDGET_EXCEEDED"),
            (("A", "ops", True), ValueError, "BUDGET_EXCEEDED"),
            (("B", "ops", 1), ValueError, "REPLAY_VERSION_MISMATCH"),
            (("A", "dev", 1), PermissionError, "SCOPE_MISMATCH"),
        ]:
            with self.assertRaisesRegex(error, reason):
                self.app.replay(self.run_record, *options)
            self.assertEqual(self.app.searches, 1)

    def test_mode_drift(self):
        self.assertEqual(self.app.replay(self.run_record, "A", "ops", 1, vector=False), "drift")

    def test_changed_policy(self):
        self.app.policy["ops"] = 30
        self.assertEqual(self.app.replay(self.run_record, "A", "ops", 1), "drift")
