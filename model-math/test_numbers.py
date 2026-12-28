import unittest

from numbers_demo import activated, reward, weighted


class Intuition(unittest.TestCase):
    def test_weights(self):
        self.assertAlmostEqual(weighted([0.2, 0.8], [10, 30]), 26)
        with self.assertRaises(ValueError):
            weighted([0.2, 0.8], [10])

    def test_shared(self):
        self.assertEqual(activated([(1, 2), (1, 2)]), 40)
        self.assertEqual(activated([(1, 2), (3, 4), (5, 6), (7, 8)]), 100)
        with self.assertRaises(ValueError):
            activated([(3, 3)])

    def test_invalid_expert_ids(self):
        for groups in ([(True, 2)], [(1.0, 2)], [(0, 3)], [(2, 9)], iter(())):
            with self.assertRaises(ValueError):
                activated(groups)

    def test_read_weights_once(self):
        self.assertEqual(weighted(iter([0.2, 0.8]), [10, 30]), 26)
        for weight in (float("nan"), True, float("inf")):
            with self.assertRaises(ValueError):
                weighted([weight], [12])

    def test_wrong_value(self):
        """金额字段类型正确，就能给满分吗？

        目标金额为 18。
        数字 80 只能通过格式评分，字符串“18”两项都不通过，数字 18 才同时满足格式与数值要求。
        """
        self.assertEqual(reward({"amount": 18}, 18), (1, 1))
        self.assertEqual(reward({"amount": 80}, 18), (1, 0))
        self.assertEqual(reward({"amount": "18"}, 18), (0, 0))

    def test_request_budget_and_experts(self):
        from experts import active, total
        from window import remaining

        self.assertEqual((remaining, active, total), (294, 40, 100))

    def test_same_experts_reversed_order(self):
        self.assertEqual(activated([(2, 5), (5, 2)]), 40)
        self.assertEqual(activated([(2, 5), (5, 8)]), 50)
