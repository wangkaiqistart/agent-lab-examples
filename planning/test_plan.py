from unittest import TestCase

from plan import GRAPH, PlanStore


class PlanningTests(TestCase):
    def setUp(self):
        self.p = PlanStore(GRAPH, 1)

    def test_atomic(self):
        for bad in [dict(GRAPH, 修补=["回归"]), dict(GRAPH, 修补=["未知"]), {}]:
            with self.assertRaises(ValueError):
                self.p.revise(1, bad)
        self.assertEqual((self.p.revision, self.p.left, self.p.ready()), (1, 1, ["复现"]))

    def test_late_failure(self):
        """计划全部完成后，修补步骤又收到失败结果，应该撤销哪些完成标记？

        向同一版本追加一条修补失败记录。
        历史保留六条，已完成集合只剩复现，当前只允许重新修补，依赖它的验证需要重做。
        """
        for stage in GRAPH:
            self.p.complete(stage, 1, True)
        self.p.complete("修补", 1, False)
        self.assertEqual(self.p.done, {"复现"})
        self.assertEqual(self.p.ready(), ["修补"])
        self.assertEqual(len(self.p.history), 6)

    def test_obsolete(self):
        self.p.revise(1, GRAPH)
        with self.assertRaises(ValueError):
            self.p.complete("复现", 1, True)
        with self.assertRaises(ValueError):
            self.p.revise(2, GRAPH)
        self.assertEqual(self.p.done, set())

    def test_early(self):
        with self.assertRaises(ValueError):
            self.p.complete("交付", 1, True)
