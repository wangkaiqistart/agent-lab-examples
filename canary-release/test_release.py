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

    def test_repeated_fields_are_not_a_single_status(self):
        for first in ("failed", "ready"):
            body = '{"status":"' + first + '","status":"ready"}'
            self.assertFalse(compatible("B", body))

    def test_invalid_shape(self):
        for value in ('"ready"', '{"status":"ready","evil":true}', "ready"):
            self.assertFalse(compatible("B", value))

    def test_unknown_metrics_hold_except_for_confirmed_incompatibility(self):
        for value in (None, -1, float("nan"), float("inf"), True, "200", 10**360):
            self.assertEqual(decision(100, 0, value, False), "hold")
        self.assertEqual(decision(100, None, 5, False), "hold")
        self.assertEqual(decision(None, None, None, True), "rollback")

    def test_criteria(self):
        self.assertEqual(decision(100, 5, 2000, False), "expand")
        for row in [(99, 0, 10), (100, 6, 10), (100, 5, 2001)]:
            self.assertEqual(decision(*row, False), "hold")
        self.assertEqual(decision(1, 0, 10, True), "rollback")

    def test_case_and_group(self):
        self.assertTrue(compatible("A", "ready"))
        self.assertTrue(compatible("B", '{"status":"ready"}'))
        for response in ("READY", "not ready", "ready "):
            self.assertFalse(compatible("A", response))
        for response in ('{"status":"READY"}', "{"):
            self.assertFalse(compatible("B", response))
        with self.assertRaises(KeyError):
            start({"stable": "A"}, "other")
        with self.assertRaises(ValueError):
            start({"pilot": "C"}, "pilot")
        self.assertEqual(decision(100, True, 100, False), "hold")
