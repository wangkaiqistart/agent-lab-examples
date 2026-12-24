import unittest

from choose import choose
from delivery import decide
from shipping import next_step
from tickets import rank


class DecisionTests(unittest.TestCase):
    def test_need_region(self):
        self.assertEqual(next_step({"stock": 8}), "ask_region")
        self.assertEqual(
            next_step({"region": "南京", "warehouse": "BJ", "tomorrow": None}), "unknown"
        )

    def test_precondition(self):
        self.assertEqual(rank((0, 1))[0], "r2")
        self.assertEqual(choose(None, [2], 0, False), "ask")
        self.assertEqual(choose("普通", [1, 2], 2, True), "conflict")
        self.assertEqual(choose("普通", [], 0, True), "insufficient")

    def test_timeout(self):
        state = {"A": "verified", "B": "verified"}
        self.assertEqual(decide(state, 1), ("draft", ["C"]))
        state["C"] = "timeout"
        self.assertEqual(decide(state, 1), ("retry", ["C"]))
        state["C"] = "verified"
        self.assertEqual(decide(state, 0), "publishable")
