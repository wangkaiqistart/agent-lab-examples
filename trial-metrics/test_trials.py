import unittest
from fractions import Fraction
from itertools import combinations, product

from trials import release_gate, summarize


class Trials(unittest.TestCase):
    def test_enumerate(self):
        for n in range(1, 7):
            for labels in product(("pass", "fail"), repeat=n):
                for k in range(1, n + 1):
                    rows = list(combinations(labels, k))
                    actual = summarize(labels, k)
                    self.assertEqual(
                        actual["any"], Fraction(sum("pass" in r for r in rows), len(rows))
                    )
                    self.assertEqual(
                        actual["all"], Fraction(sum("fail" not in r for r in rows), len(rows))
                    )

    def test_unknown(self):
        """一次通过、一次未知，能继续计算多次尝试的成功概率吗？

        保留已观察到的通过占比 1/2，将至少一次成功和全部成功的估计同时留空。
        未知既不能删掉，也不能擅自补成失败。
        """
        result = summarize(["pass", "unknown"], 1)
        self.assertEqual(result, {"observed": Fraction(1, 2), "any": None, "all": None})

    def test_invalid(self):
        for k in [0, 2, True]:
            with self.assertRaises(ValueError):
                summarize(["pass"], k)

    def test_gate(self):
        self.assertEqual(release_gate("trial", "a", "b", True, "pass"), "pending")
        self.assertEqual(release_gate("trial", "a", "a", False, "pass"), "reject")
        self.assertEqual(release_gate("trial", "a", "a", True, "pass"), "accept")
        self.assertEqual(release_gate("protocol_test", "a", "a", True, "pass"), "excluded")

    def test_matching_placeholders_are_not_a_version(self):
        for bad in ("", " ", "\t", 1, True, None, ["r1"]):
            with self.subTest(version=bad):
                self.assertEqual(release_gate("trial", bad, bad, True, "pass"), "pending")
        self.assertEqual(release_gate("trial", "r1", "r1", True, "pass"), "accept")

    def test_unknown_in_denominator(self):
        labels = ["pass", "pass", "pass", "unknown"]
        self.assertEqual(
            summarize(labels, 2), {"observed": Fraction(3, 4), "any": None, "all": None}
        )
        with self.assertRaises(ValueError):
            summarize(["pass", "skipped"], 1)
        self.assertEqual(release_gate("trial", "a", "a", True, "unknown"), "pending")
        self.assertEqual(release_gate("trial", "a", "a", True, "fail"), "reject")
