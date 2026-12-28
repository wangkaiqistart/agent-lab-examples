import unittest
from dataclasses import replace

from compare import PLAN, compare, sample


class Pairs(unittest.TestCase):
    def test_reorder(self):
        a, b = sample()
        self.assertEqual(
            compare(PLAN, a, b[::-1]), (["improved", "unchanged", "regressed"], "hold")
        )

    def test_missing_both(self):
        """两版恰好都漏掉最后一题，配对比较能发现吗？

        从两份结果同时删掉末项，保留原评测计划。
        缺失题必须标为 unpaired，发布结论为 hold。
        只比较两边的交集会漏掉它。
        """
        a, b = sample()
        changes, verdict = compare(PLAN, a[:-1], b[:-1])
        self.assertEqual((changes[-1], verdict), ("unpaired", "hold"))

    def test_duplicate(self):
        a, b = sample()
        with self.assertRaises(ValueError):
            compare(PLAN, a, b + b)

    def test_drift(self):
        a, b = sample()
        for field in [dict(revision="other"), dict(trial=2), dict(experiment="other")]:
            b[-1] = (replace(PLAN[-1], **field), "pass")
            self.assertEqual(compare(PLAN, a, b)[1], "hold")

    def test_gate(self):
        a, b = sample()
        b[-1] = (PLAN[-1], "pass")
        self.assertEqual(compare(PLAN, a, b)[1], "accept")
        a[0] = (PLAN[0], "unknown")
        self.assertEqual(compare(PLAN, a, b)[1], "hold")

    def test_extra_key_is_outside_changes(self):
        a, b = sample()
        b[-1] = (PLAN[-1], "pass")
        changes, verdict = compare(PLAN, a, b)
        self.assertEqual(verdict, "accept")
        extra = (replace(PLAN[0], trial=2), "pass")
        for left, right in [(a + [extra], b), (a, b + [extra]), (a + [extra], b + [extra])]:
            self.assertEqual(compare(PLAN, left, right), (changes, "hold"))

    def test_no_missing_or_failed_core_case(self):
        a, b = sample()
        self.assertEqual(compare(PLAN, a, b[:-1]), (["improved", "unchanged", "unpaired"], "hold"))
        self.assertEqual(compare(PLAN, a, a), (["unchanged"] * 3, "hold"))

    def test_bool_cannot_match_trial_one(self):
        a, b = sample()
        b[-1] = (replace(PLAN[-1], trial=True), "pass")
        with self.assertRaises(ValueError):
            compare(PLAN, a, b)
