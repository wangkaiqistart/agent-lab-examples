import unittest

from budget import allow, summarize


class Budget(unittest.TestCase):
    def test_unknown_steps(self):
        """总量 1500、请求上限 1000，能判定哪一步超限吗？

        只提供汇总用量。
        总量高于请求值应为真，单步是否超限仍为未知。
        没有分步回执时，强行填真或假都会丢失信息。
        """
        row = summarize(1000, 1500)
        self.assertTrue(row["above_request_value"])
        self.assertIsNone(row["step_exceeded"])

    def test_breakdown(self):
        row = summarize(1000, 1500, steps=[700, 800], reasoning=500)
        self.assertFalse(row["step_exceeded"])
        self.assertTrue(allow(2400, [row], 900))
        self.assertFalse(allow(2400, [row], 901))

    def test_missing(self):
        self.assertFalse(allow(2400, [summarize(1000, None)], 10))
        self.assertTrue(allow(2400, [summarize(1000, 0)], 10))

    def test_generator_receipts(self):
        row = summarize(1000, 1500, steps=iter([700, 800]))
        self.assertFalse(row["step_exceeded"])
        self.assertTrue(allow(2400, iter([row]), 900))
        self.assertFalse(allow(2400, iter([row]), 901))
        self.assertTrue(summarize(1000, 1500, steps=iter([1001, 499]))["step_exceeded"])

    def test_invalid_receipts_do_not_restore_budget(self):
        for row in [{}, {"total": True}, {"total": -100}, None]:
            self.assertFalse(allow(2400, iter([row]), 900))

    def test_multiple_receipts_and_an_unused_budget(self):
        rows = [{"total": 100}, {"total": 200}]
        self.assertTrue(allow(300, [], 300))
        self.assertFalse(allow(300, iter(rows), 1))
        self.assertTrue(allow(301, iter(rows), 1))
        self.assertFalse(allow(301, iter([*rows, {}]), 1))
        with self.assertRaises(ValueError):
            summarize(0, 0)

    def test_invalid(self):
        for opts in [dict(steps=[1, 2]), dict(reasoning=1200), dict(steps=[-1, 1001])]:
            with self.assertRaises(ValueError):
                summarize(1000, 1000, **opts)
