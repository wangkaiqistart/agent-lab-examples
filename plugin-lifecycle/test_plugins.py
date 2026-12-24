import unittest

from plugins import PluginManager, demo


class PluginTests(unittest.TestCase):
    def test_retry_only_failed(self):
        """清理 B 失败后，重试会把已清理的 A 和 C 再执行一遍吗？

        核对完整顺序为 C、B、A、B。
        重试只运行失败项，最后同时检查清理队列与工具表都为空。
        """
        log, manager = demo()
        self.assertEqual(log, ["C", "B", "A", "B"])
        self.assertFalse(manager.actions)
        self.assertFalse(manager.tools)

    def test_collision(self):
        manager = PluginManager()
        manager.load("other", lambda register, undo: register("search", len))

        def fail(register, undo):
            register("orders", sum)
            register("search", sum)

        with self.assertRaises(ValueError):
            manager.load("new", fail)
        self.assertEqual(manager.tools, {"search": len})
        self.assertNotIn("new", manager.actions)

    def test_no_duplicate(self):
        manager = PluginManager()
        manager.load("orders", lambda register, undo: None)
        with self.assertRaises(ValueError):
            manager.load("orders", lambda register, undo: None)
        self.assertEqual(manager.unload("orders"), [])
        self.assertEqual(manager.unload("orders"), [])
