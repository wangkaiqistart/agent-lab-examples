import unittest
from dataclasses import replace

from cache import Scope, ask, schedule


class Cache(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("a", "staff", "today", "basic")
        self.cache = {}
        self.options = {"cache": self.cache, "enabled": {"retrieve", "embed", "body"}}
        self.result = ask(self.scope, "q", authorized=True, **self.options)

    def test_revoke(self):
        """权限撤销前已经预热缓存，再查同一个问题会返回旧正文吗？

        保留相同作用域、问题和热缓存，仅关闭当前授权。
        再次调用必须抛出 PermissionError，证明命中缓存也不能绕过权限检查。
        """
        with self.assertRaises(PermissionError):
            ask(self.scope, "q", authorized=False, **self.options)

    def test_scope(self):
        for key in ("tenant", "grants", "corpus", "policy"):
            cold = ask(
                replace(self.scope, **{key: "other"}), "q", authorized=True, **self.options
            )
            self.assertEqual(cold, self.result)
        _, counts = ask(self.scope, "q", authorized=True, **self.options)
        self.assertEqual(dict(counts), {"generate": 1})

    def test_counts(self):
        for layer in ("embed", "retrieve", "body"):
            cache = {}
            for _ in range(2):
                _, counts = ask(self.scope, "q", cache, {layer}, authorized=True)
            self.assertEqual(counts[layer], 0)
            self.assertEqual(counts["body"], 0 if layer == "body" else 3)
            self.assertEqual(counts["generate"], 1)

    def test_scheduling(self):
        self.assertEqual(schedule(1, 1)[:2], (44, 880))
        self.assertEqual(schedule(8, 1)[:2], (9, 355))
        self.assertLess(schedule(8, 4)[1], 355)

    def test_interactive_jobs_follow_background(self):
        self.assertEqual(schedule(8, 1)[2], [295, 315, 335, 355])
        self.assertEqual(schedule(8, 4), (9, 110, [75, 75, 75, 95]))
        for args in [(False, 1), (8, 0), (None, 2), (1, "4")]:
            with self.assertRaises(ValueError):
                schedule(*args)
