import unittest

from search import NODES, answer, eligible, hybrid_retrieve


class Scope(unittest.TestCase):
    def test_cut_too_early(self):
        """先取第一名再检查访问范围，会漏掉什么？

        固定榜单 A、B、C，仅 C 合格。
        先截取一条再过滤会返回空集合，先确定范围再取一条应命中 C。
        """
        words = ["A", "B", "C"]
        allowed = eligible(NODES, "mall", "new", "code")
        self.assertEqual([key for key in words[:1] if key in allowed], [])
        self.assertEqual(
            hybrid_retrieve(NODES, [], words, project="mall", version="new", kind="code", k=1),
            ["C"],
        )

    def test_both_paths(self):
        for a, b in [("EAD", "XBC"), ("CAB", "ED"), ("C", "C")]:
            opts = dict(project="mall", version="new", k=3)
            self.assertEqual(hybrid_retrieve(NODES, a, b, kind="code", **opts), ["C"])
            self.assertEqual(hybrid_retrieve(NODES, a, b, kind="unknown", **opts), [])

    def test_no_scope(self):
        with self.assertRaises(ValueError):
            eligible(NODES, "", "new", "code")

    def test_generation_timeout(self):
        def slow(keys):
            raise TimeoutError

        self.assertEqual(answer(["C"], slow), ("generation_timeout", ["C"], None))
        self.assertEqual(answer([], slow), ("no_evidence", [], None))
