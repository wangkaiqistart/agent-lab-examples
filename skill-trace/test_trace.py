import unittest

from inspect_skill import evaluate, sample


class TraceChecks(unittest.TestCase):
    def test_failed_or_wrong_read(self):
        for mismatch in [dict(path="other/SKILL.md"), dict(ok=False), dict(body="old")]:
            records = sample()
            records[1].update(mismatch)
            self.assertEqual(evaluate("review", records), "selected")

    def test_explicit(self):
        records = sample()
        records[1]["action"] = "expand"
        self.assertEqual(evaluate("review", records), "reported")

    def test_mixed_tasks(self):
        records = sample()
        records[2]["task"] = "other"
        self.assertEqual(evaluate("review", records), "loaded")

    def test_incomplete(self):
        records = sample()
        records[-1]["items"].pop()
        self.assertEqual(evaluate("review", records), "executed")
