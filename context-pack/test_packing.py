import unittest
from dataclasses import replace

from packing import Block, compact_test_result, pack, sample


class Packing(unittest.TestCase):
    def test_original_order(self):
        rows = sample()
        self.assertEqual(pack(rows, 794), rows)
        self.assertEqual(pack(rows, 194), [rows[0], rows[2]])
        self.assertEqual(pack(iter(rows), 194), [rows[0], rows[2]])
        failures = iter([("equal", 100, False, True)])
        self.assertIn("1/1", compact_test_result("test-001", "v1", failures))
        self.assertIn("equal", rows[2].text)
        self.assertNotIn("before", rows[2].text)

    def test_required_overflows(self):
        with self.assertRaisesRegex(ValueError, "REQUIRED_TOO_LARGE"):
            pack(sample(), 193)

    def test_do_not_discard_broken_calls(self):
        """输入预算为零时，能直接扔掉结果缺失的可选工具调用吗？

        分别删除结果和换成错误的配对标识。
        即使条目可丢弃、预算为零，也要先报告 MISSING_TOOL_RESULT，避免裁剪掩盖损坏的历史。
        """
        for result in [None, "wrong"]:
            bad = replace(sample()[-1], required=False, result=result)
            with self.assertRaisesRegex(ValueError, "MISSING_TOOL_RESULT"):
                pack([bad], 0)

    def test_duplicate(self):
        b = sample()[-1]
        for copy in [b, replace(b, key="second")]:
            with self.assertRaises(ValueError):
                pack([b, copy], 999)

    def test_use_residual_budget(self):
        small = Block("note", "备注", 3)
        self.assertEqual(pack(sample() + [small], 197)[-1], small)

    def test_wrong_id_is_rejected_even_when_required_blocks_are_too_large(self):
        rows = sample()
        self.assertEqual(pack(rows, 722), [rows[0], rows[2]])
        for call, result in [("test-001", "test-002"), (" ", " "), (1, True)]:
            rows[-1] = replace(rows[-1], call=call, result=result)
            for budget in (193, 794):
                with self.assertRaisesRegex(ValueError, "MISSING_TOOL_RESULT"):
                    pack(rows, budget)

    def test_bool_observations_cannot_be_inferred_from_identity(self):
        for bad in (None, 0, 1, "false"):
            with self.assertRaisesRegex(ValueError, "布尔断言"):
                compact_test_result("test-001", "v1", [("equal", 100, bad, bad)])

    def test_bad_cost(self):
        for cost in (True, -1, 0, 1.5):
            with self.assertRaisesRegex(ValueError, "成本无效"):
                pack([Block("a", "无效", cost)], 10)
