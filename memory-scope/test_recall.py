import sqlite3
import unittest

from recall import recall, remember, sample


class Recall(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        sample(self.db)

    def test_scope_and_time(self):
        """同一个时长键，在生效边界应该读到哪一条？

        仓储范围在时刻 29 读到 30 分钟，时刻 30 切为 60 分钟，时刻 100 已缺失。
        计费范围在时刻 30 仍是 5 分钟。
        """
        self.assertEqual(recall(self.db, "billing", "ttl", 30)[1][0][0], "5 分钟")
        self.assertEqual(recall(self.db, "warehouse", "ttl", 29)[1][0][0], "30 分钟")
        self.assertEqual(recall(self.db, "warehouse", "ttl", 30)[1][0][0], "60 分钟")
        self.assertEqual(recall(self.db, "warehouse", "ttl", 100)[0], "missing")

    def test_conflict(self):
        remember(self.db, "warehouse", "ttl", "extra", "40 分钟", "other.md", 31, 90)
        self.assertEqual(
            recall(self.db, "warehouse", "ttl", 31),
            ("conflict", [("40 分钟", "other.md"), ("60 分钟", "policy-new.md")]),
        )

    def test_atomic_replace(self):
        with self.assertRaises(sqlite3.IntegrityError):
            remember(self.db, "warehouse", "ttl", "old", "50 分钟", "more.md", 50, 90, "new")
        self.assertEqual(recall(self.db, "warehouse", "ttl", 50)[1][0][0], "60 分钟")

    def test_invalid_reference(self):
        with self.assertRaises(ValueError):
            remember(
                self.db, "warehouse", "ttl", "extra", "50 分钟", "more.md", 50, 90, "unknown"
            )

    def test_bad_source_or_time_cannot_shorten_current_rule(self):
        for source, start in (("  ", 40), ("other.md", True), ("other.md", 45.5)):
            with self.assertRaises(ValueError):
                remember(
                    self.db, "warehouse", "ttl", "next", "40 分钟", source, start, 100, "new"
                )
        self.assertEqual(
            recall(self.db, "warehouse", "ttl", 99), ("found", [("60 分钟", "policy-new.md")])
        )
        with self.assertRaises(ValueError):
            recall(self.db, "warehouse", "ttl", True)
