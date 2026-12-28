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

    def test_delivery_needs_both_stock_and_carrier(self):
        state = {"region": "南京", "warehouse": "BJ", "tomorrow": True}
        self.assertEqual(next_step(state), "unknown")
        self.assertEqual(next_step(dict(state, stock=0)), "find_stock")
        self.assertEqual(next_step(dict(state, stock=True)), "unknown")
        self.assertEqual(next_step(dict(state, stock=2)), "yes")
        self.assertEqual(next_step(dict(state, stock=2, tomorrow=1)), "unknown")
        self.assertEqual(next_step(dict(state, stock=2, tomorrow=False)), "no")

    def test_precondition(self):
        self.assertEqual(rank((0, 1))[0], "r2")
        self.assertEqual(choose(None, [2], 0, False), "ask")
        self.assertEqual(choose("普通", [1, 2], 2, True), "conflict")
        self.assertEqual(choose("普通", [], 0, True), "insufficient")

    def test_consume_evidence_once(self):
        for evidence, expected in (([], "insufficient"), ([1, 1], "cite"), ([1, 2], "conflict")):
            self.assertEqual(choose("普通", iter(evidence), 0, False), expected)
        self.assertEqual(choose("普通", iter([]), 1, False), "rewrite_internal")

    def test_timeout(self):
        """只差一项检查时，超时能否算作已经完成？

        A、B 已核实，缺 C 时只生成草稿。
        C 超时且仍有预算时只重试 C，补齐 C 的核实记录后才允许发布。
        """
        state = {"A": "verified", "B": "verified"}
        self.assertEqual(decide(state, 1), ("draft", ["C"]))
        state["C"] = "timeout"
        self.assertEqual(decide(state, 1), ("retry", ["C"]))
        state["C"] = "verified"
        self.assertEqual(decide(state, 0), "publishable")

    def test_query_has_two_coordinates(self):
        self.assertEqual(rank(iter([0, 1])), ["r2", "r1"])
        for query in ((1,), (0, 1, 2), (True, 1), (1, float("nan"))):
            with self.assertRaises(ValueError):
                rank(query)

    def test_do_not_infer_permission_or_budget(self):
        self.assertEqual(choose("  ", [], 2, True), "ask")
        self.assertEqual(choose("普通", [], 2, "false"), "rewrite_internal")
        self.assertEqual(choose("普通", [], True, True), "insufficient")
        state = {"A": "verified", "B": "timeout", "C": "timeout"}
        self.assertEqual(decide(state, True), ("draft", ["B", "C"]))
        self.assertEqual(decide(state, 1), ("retry", ["B", "C"]))
