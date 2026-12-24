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

    def test_wrong_value(self):
        self.assertEqual(reward({"amount": 18}, 18), (1, 1))
        self.assertEqual(reward({"amount": 80}, 18), (1, 0))
        self.assertEqual(reward({"amount": "18"}, 18), (0, 0))

    def test_request_budget_and_experts(self):
        from experts import active, total
        from window import remaining

        self.assertEqual((remaining, active, total), (294, 40, 100))
