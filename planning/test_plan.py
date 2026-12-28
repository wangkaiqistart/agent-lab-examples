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

    def test_failed_revisions_preserve_the_current_plan(self):
        self.p.complete("复现", 1, True)

        def snapshot():
            return (
                self.p.graph.copy(),
                self.p.revision,
                self.p.left,
                self.p.done.copy(),
                self.p.history.copy(),
            )

        original = snapshot()
        for revision, graph in [
            (1, dict(GRAPH, 修补=["回归"])),
            (1, dict(GRAPH, 修补=["复现", "复现"])),
            (2, GRAPH),
            (True, GRAPH),
        ]:
            with self.assertRaises(ValueError):
                self.p.revise(revision, graph)
            self.assertEqual(snapshot(), original)
        self.p.revise(1, dict(GRAPH, 复核=["交付"]))
        self.assertEqual(self.p.history, [(1, "复现", True)])
        self.assertFalse(self.p.done)
        committed = snapshot()
        with self.assertRaises(ValueError):
            self.p.revise(2, GRAPH)
        self.assertEqual(snapshot(), committed)

    def test_bad_revision_and_budget_types(self):
        for value in (True, -1, 1.2, float("inf")):
            with self.assertRaises(ValueError):
                PlanStore(GRAPH, value)
        with self.assertRaises(ValueError):
            self.p.complete("复现", True, True)
        self.assertEqual(self.p.history, [])
