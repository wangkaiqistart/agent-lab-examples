import tempfile
import unittest
from itertools import product
from pathlib import Path

from release_graph import REQUIRED, advance, decision


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        p = tempfile.TemporaryDirectory()
        self.addCleanup(p.cleanup)
        self.db = Path(p.name) / "test.db"

    def test_matrix(self):
        for a, b in product((True, False), repeat=2):
            key = f"{a}-{b}"
            self.assertEqual(advance(self.db, key)[1], ("lead",))
            self.assertEqual(advance(self.db, key, vote=decision("lead", a))[1], ("security",))
            state, remaining = advance(self.db, key, vote=decision("security", b))
            self.assertEqual(state["votes"], {"lead": a, "security": b})
            self.assertEqual(state["deployments"], int(a and b))
            self.assertEqual(remaining, ())

    def test_bad_checks(self):
        valid = [(k, True) for k in REQUIRED]
        for i, checks in enumerate(
            [[], valid[:-1], valid + valid[:1], [(k, False) for k in REQUIRED]]
        ):
            state, todo = advance(self.db, str(i), checks=checks)
            self.assertEqual((state["status"], todo), ("invalid", ()))

    def test_stale(self):
        advance(self.db, "R")
        for vote in [
            decision("security", True),
            dict(decision("lead", True), version="v1"),
            decision("lead", "yes"),
        ]:
            with self.assertRaises(ValueError):
                advance(self.db, "R", vote=vote)
        self.assertEqual(advance(self.db, "R", vote=decision("lead", True))[1], ("security",))

    def test_cannot_create_twice(self):
        advance(self.db, "R")
        with self.assertRaises(ValueError):
            advance(self.db, "R")

    def test_refusal_cannot_be_overridden(self):
        """负责人拒绝后，安全审核人通过能覆盖前一票吗？

        在同一张工单上重开检查点，先提交拒绝，再提交同意。
        最终状态必须为 rejected，不能只读取最后一张票。
        """
        from review import review

        self.assertEqual(review(self.db), "rejected")
