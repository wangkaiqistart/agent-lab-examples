import unittest

from tasks import Offer, Release, route, transfer


class Work(unittest.TestCase):
    def test_receipt_needed(self):
        a, b = Offer("A", 740, 0), Offer("B", 700, 15)
        self.assertEqual(transfer([a, b]), ("confirm", b))
        self.assertEqual(transfer([b], Offer("B", 700, 8)), ("confirm", b))
        self.assertEqual(transfer([b], b), ("submit", b))
        status = {"offer": b, "new": "issued"}
        self.assertEqual(transfer([b], b, status), ("pending", b))
        self.assertEqual(transfer([b], b, {**status, "old": "closed"}), ("done", b))
        self.assertEqual(transfer([Offer("C", 720, 0)])[0], "no_candidate")

    def test_limits(self):
        self.assertEqual(
            [
                route(i, "invoice", visible=True, observations=["pending"] * 4)[1]
                for i in range(1, 6)
            ],
            [0, 0, 1, 2, 3],
        )
        self.assertEqual(
            route(5, "lost", visible=True, observations=["unknown", "received"]),
            ("verified", 2),
        )
        for level in (3, 4, 5):
            self.assertEqual(route(level, "lost"), ("denied", 0))

    def test_evidence_needed(self):
        release = Release("v2", {"web": "修改列表"})
        self.assertEqual(release.missing(), ["api"])
        self.assertEqual(release.execute(lambda name: ("v1", "旧版"), budget=2), "draft")
        self.assertEqual(release.trace, ["api", "api"])
        self.assertEqual(release.execute(lambda name: ("v2", "分页")), "ready")
        self.assertEqual(release.missing(), [])
        self.assertEqual(release.evidence["api"], "分页")

    def test_handoff(self):
        release = Release("v2")
        rows = [("api", "v2", "分页"), ("web", "v2", "增加下一页")]
        self.assertEqual(release.merge([rows[0], rows[0]]), "incomplete")
        self.assertEqual(release.merge([rows[0], ("web", "v1", "旧实现")]), "review")
        self.assertEqual(release.evidence, {})
        self.assertEqual(release.merge(reversed(rows)), "ready")
        self.assertEqual(release.merge([rows[0], ("web", "v2", "删除按钮")]), "review")
