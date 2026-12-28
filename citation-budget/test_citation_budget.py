import unittest
from dataclasses import replace

from citation_budget import render, sample, select, verify


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.rows = sample()

    def pack(self, window=100):
        return select(self.rows, "ops", "v2", window, 40)

    def test_scope_before_ranking(self):
        status, rows = self.pack(500)
        self.assertEqual(status, "ready")
        self.assertEqual([x.source for x in rows], ["entry.py", "ops.md", "note.md"])
        self.assertNotIn("30 分钟", render(rows))

    def test_order_and_numbering(self):
        status, rows = self.pack()
        self.assertEqual(status, "ready")
        self.assertEqual(sum(row.cost for row in rows), 60)
        self.assertEqual(
            render(rows).splitlines(),
            [
                "[1] entry.py 登录入口调用过期检查。",
                "[2] ops.md 运维部会话有效期为 10 分钟。",
            ],
        )

    def test_boundary(self):
        self.assertEqual(self.pack(80), ("ready", [self.rows[3]]))
        self.assertEqual(self.pack(79), ("too_large", []))
        self.assertEqual(self.pack(0), ("too_large", []))

    def test_budget_range(self):
        for window in range(150):
            status, rows = self.pack(window)
            if window >= 80:
                self.assertEqual(status, "ready")
                self.assertIn(self.rows[3], rows)
                self.assertLessEqual(sum(r.cost for r in rows) + 40, window)
            else:
                self.assertEqual((status, rows), ("too_large", []))

    def test_empty_and_background_only(self):
        self.assertEqual(select([], "ops", "v2", 100, 0), ("no_rule", []))
        del self.rows[3]
        self.assertEqual(self.pack(), ("no_rule", []))

    def test_conflicting_rules(self):
        self.rows.append(replace(self.rows[3], source="other.md", minutes=30, text="30 分钟"))
        self.assertEqual(self.pack(), ("conflict", []))

    def test_number_not_enough(self):
        """一条依据足以支持结论，再附一个无关编号会更好吗？

        回答 10 时单引第 2 条得到支持，增加第 1 条后应被拒绝。
        把数值改成 30 也会失败。
        要求逐条核查每个引用。
        """
        _, rows = self.pack()
        self.assertEqual(verify(rows, 10, [2]), "supported")
        self.assertEqual(verify(rows, 30, [2]), "unsupported")
        self.assertEqual(verify(rows, 10, [1]), "unsupported")
        self.assertEqual(verify(rows, 10, [2, 1]), "unsupported")

    def test_unknown_reference(self):
        _, rows = self.pack()
        self.assertEqual(verify(rows, 10, []), "missing")
        for cites in ([0], [-1], [3], [True], [2, 3]):
            self.assertEqual(verify(rows, 10, cites), "out_of_range")

    def test_numbering_changes_when_the_window_shrinks(self):
        _, rows = self.pack(80)
        self.assertEqual(verify(rows, 10, [1]), "supported")
        self.assertEqual(verify(rows, 10, [2]), "out_of_range")

    def test_citations_are_checked_even_when_passed_as_an_iterator(self):
        _, rows = self.pack(80)
        self.assertEqual(verify(rows, 10, iter(())), "missing")
        self.assertEqual(verify(rows, 999, iter([1])), "unsupported")
        self.assertEqual(verify(rows, 10, iter([1])), "supported")
        self.rows[3] = replace(self.rows[3], minutes=True)
        with self.assertRaises(ValueError):
            self.pack(80)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            self.pack(-1)
        self.rows.append(self.rows[3])
        with self.assertRaises(ValueError):
            self.pack()
        self.rows[-1] = replace(self.rows[-1], source="empty", cost=0)
        with self.assertRaises(ValueError):
            self.pack()


if __name__ == "__main__":
    unittest.main()
