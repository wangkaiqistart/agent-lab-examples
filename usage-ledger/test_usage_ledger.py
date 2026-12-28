import unittest
from itertools import permutations

from usage_ledger import Receipt, accept, report


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.ledger = {}

    def add(self, attempt, cost, run="R7", tenant="alpha"):
        return accept(self.ledger, Receipt(tenant, run, attempt, cost))

    def totals(self):
        return report(self.ledger, "alpha")

    def test_actual_retry(self):
        self.add("A", 300)
        self.add("B", 700)
        self.assertEqual(
            self.totals(),
            {
                "runs": 1,
                "attempts": 2,
                "known_micros": 1000,
                "unknown_attempts": 0,
                "total_micros": 1000,
            },
        )

    def test_redelivery(self):
        self.assertEqual(self.add("B", 700), "new")
        self.assertEqual(self.add("B", 700), "ignored")
        self.assertEqual(self.totals()["total_micros"], 700)

    def test_unknown_is_not_free(self):
        """一次尝试未结算，另一次已知是 700，能把 700 当总额吗？

        记录 A 的未知费用与 B 的已知费用。
        已知小计为 700 微美元，待结算次数为一，总额保持未知。
        补齐回执之前不能把未知记成零。
        """
        self.add("A", None)
        self.add("B", 700)
        self.assertIsNone(self.totals()["total_micros"])
        self.assertEqual(self.totals()["known_micros"], 700)
        self.assertEqual(self.totals()["unknown_attempts"], 1)

    def test_zero_is_known(self):
        self.add("A", 0)
        self.assertEqual(self.totals()["total_micros"], 0)
        self.assertEqual(self.totals()["unknown_attempts"], 0)

    def test_delayed_settlement(self):
        self.add("A", None)
        self.assertEqual(self.add("A", 300), "settled")
        self.assertEqual(self.add("A", None), "ignored")
        self.assertEqual(self.totals()["total_micros"], 300)

    def test_distinct_scopes(self):
        self.add("A", 20)
        self.add("A", 30, run="R8")
        self.add("A", 50, tenant="beta")
        self.assertEqual(self.totals()["runs"], 2)
        self.assertEqual(self.totals()["total_micros"], 50)
        self.assertEqual(report(self.ledger, "beta")["attempts"], 1)

    def test_conflicting_cost(self):
        self.add("A", 20)
        with self.assertRaises(ValueError):
            self.add("A", 21)
        self.assertEqual(self.totals()["total_micros"], 20)

    def test_missing_attempt_needs_an_independent_list(self):
        self.add("B", 700)
        self.assertEqual(self.totals()["unknown_attempts"], 0)
        issued = {("alpha", "R7", key) for key in ("A", "B")}
        self.assertEqual(issued - self.ledger.keys(), {("alpha", "R7", "A")})
        self.add("A", None)
        self.assertFalse(issued - self.ledger.keys())
        self.assertIsNone(self.totals()["total_micros"])

    def test_bad_receipt(self):
        for attempt, cost in [("A", True), ("A", -1), ("A", 0.5), (" ", 10)]:
            with self.assertRaises(ValueError):
                self.add(attempt, cost)
        self.assertEqual(self.ledger, {})

    def test_reordering(self):
        events = [("A", None), ("B", 700), ("B", 700), ("A", 300)]
        for sequence in set(permutations(events)):
            self.ledger.clear()
            for event in sequence:
                self.add(*event)
            self.assertEqual(self.totals()["total_micros"], 1000)
            self.assertEqual(self.totals()["attempts"], 2)


if __name__ == "__main__":
    unittest.main()
