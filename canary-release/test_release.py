import unittest

from release import compatible, decision, finish, start


class Canary(unittest.TestCase):
    def test_in_flight(self):
        """路由已经切回 A，为什么仍有 B 格式的结果返回？

        切换前后各启动一个请求。
        新请求与 A 兼容，旧请求只与 B 兼容。
        需要按启动时的版本验收每条在途请求。
        """
        routes = {"pilot": "B"}
        old = start(routes, "pilot")
        routes["pilot"] = "A"
        new = start(routes, "pilot")
        self.assertTrue(compatible("A", finish(new)))
        self.assertFalse(compatible("A", finish(old)))
        self.assertTrue(compatible("B", finish(old)))

    def test_invalid_shape(self):
        for value in ('"ready"', '{"status":"ready","evil":true}', "ready"):
            self.assertFalse(compatible("B", value))

    def test_criteria(self):
        self.assertEqual(decision(100, 5, 2000, False), "expand")
        for row in [(99, 0, 10), (100, 6, 10), (100, 5, 2001)]:
            self.assertEqual(decision(*row, False), "hold")
        self.assertEqual(decision(1, 0, 10, True), "rollback")
