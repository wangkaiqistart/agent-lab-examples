import unittest

from budget import allow, summarize


class Budget(unittest.TestCase):
    def test_unknown_steps(self):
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

    def test_invalid(self):
        for opts in [dict(steps=[1, 2]), dict(reasoning=1200), dict(steps=[-1, 1001])]:
            with self.assertRaises(ValueError):
                summarize(1000, 1000, **opts)
