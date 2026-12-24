import unittest
from dataclasses import replace

from packing import Block, pack, sample


class Packing(unittest.TestCase):
    def test_original_order(self):
        rows = sample()
        self.assertEqual(pack(rows, 794), rows)
        self.assertEqual(pack(rows, 194), [rows[0], rows[2]])
        self.assertIn("equal", rows[2].text)
        self.assertNotIn("before", rows[2].text)

    def test_required_overflows(self):
        with self.assertRaisesRegex(ValueError, "REQUIRED_TOO_LARGE"):
            pack(sample(), 193)

    def test_do_not_discard_broken_calls(self):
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
