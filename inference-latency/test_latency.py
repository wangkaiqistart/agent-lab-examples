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

    def test_unusually_large_integer_milliseconds(self):
        limit = 10**360
        self.assertEqual(p95([limit]), limit)
        self.assertIsNone(capacity([Load(4, 60, limit, limit, 0)]))
        with self.assertRaises(ValueError):
            timing([1, limit], limit)

    def test_invalid_samples_do_not_raise_capacity(self):
        for first in (-1, None, True, float("nan"), float("inf")):
            self.assertIsNone(capacity([Load(8, 100, first, 800, 0)]))
        self.assertIsNone(capacity([Load(8, 100, 700, 200, 0)]))

    def test_strict_error_limit(self):
        row = Load(4, 128, 1000, 10000, 0.01)
        self.assertIsNone(capacity([row]))
        self.assertEqual(capacity([row, Load(2, 90, 1000, 10000, 0)]), 2)

    def test_monotone_stream_and_percentile(self):
        self.assertEqual(timing(iter([20, 22]), 25)["itl"], [2])
        self.assertEqual(p95(iter([1, 3, 2])), 3)
        for bad in (-1, True, None, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                p95([bad])
        for invalid, end in [([], 0), ([1], 0), ([True], 1)]:
            with self.assertRaises(ValueError):
                timing(invalid, end)

    def test_only_measured_levels(self):
        self.assertIsNone(capacity([]))
        self.assertEqual(capacity([Load(2, 80, 900, 9500, 0), Load(8, 180, 1100, 9900, 0)]), 2)
