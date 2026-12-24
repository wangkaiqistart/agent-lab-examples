import unittest

from latency import Load, capacity, p95, timing


class Latency(unittest.TestCase):
    def test_end_has_overhead(self):
        """最后一个 Token 在 580 到达，为什么整次请求耗时 600？

        固定到达时刻 400、450、530、580 和结束时刻 600。
        间隔为 50、80、50，平均为 60。
        单个 Token 没有间隔，平均值应为空。
        """
        self.assertEqual(
            timing([400, 450, 530, 580], 600),
            dict(ttft=400, itl=[50, 80, 50], tpot=60, e2e=600),
        )
        self.assertIsNone(timing([20], 20)["tpot"])

    def test_time_travel(self):
        with self.assertRaises(ValueError):
            timing([4, 2], 9)

    def test_percentile(self):
        self.assertIsNone(p95([]))
        self.assertEqual(p95(list(range(100, 0, -1))), 95)

    def test_strict_error_limit(self):
        row = Load(4, 128, 1000, 10000, 0.01)
        self.assertIsNone(capacity([row]))
        self.assertEqual(capacity([row, Load(2, 90, 1000, 10000, 0)]), 2)
