import unittest

from run import Decision, Platform, grounded


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.app = Platform()
        self.run_record = self.app.execute("demo", "A", "ops", 1, Decision(30, 1))

    def test_match_but_wrong(self):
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
        for options in [("A", "ops", 0), ("A", "ops", None), ("B", "ops", 1), ("A", "dev", 1)]:
            with self.assertRaises((ValueError, PermissionError)):
                self.app.replay(self.run_record, *options)
        self.assertEqual(self.app.searches, 1)

    def test_mode_drift(self):
        self.assertEqual(self.app.replay(self.run_record, "A", "ops", 1, vector=False), "drift")

    def test_changed_policy(self):
        self.app.policy["ops"] = 30
        self.assertEqual(self.app.replay(self.run_record, "A", "ops", 1), "drift")
