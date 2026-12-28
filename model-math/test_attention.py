import unittest
from math import log

from attention import attend, nucleus, probabilities
from learning_signals import judge, targets


class Signals(unittest.TestCase):
    def test_hide_future(self):
        w, ctx = attend([1, 1], [[1, 0], [0, 1], [20, 20]], [[10], [30], [900]], 1)
        self.assertEqual((w, ctx), ([0.5, 0.5], [20]))
        self.assertEqual(attend([1], [[1], [99]], [[7, 4], [0, 2]], 0), ([1], [7, 4]))

    def test_scale_and_shape(self):
        self.assertAlmostEqual(sum(probabilities([1000, 1001])), 1)
        self.assertLess(probabilities([1, 2], 0.5)[0], probabilities([1, 2], 1)[0])
        with self.assertRaises(ValueError):
            attend([1], [[1, 2]], [[3]], 0)
        with self.assertRaises(ValueError):
            attend([1], [[1]], [], 0)

    def test_candidates(self):
        kept = nucleus([3, 2, 1], 1, 0.8)
        self.assertEqual(list(kept), [0, 1])
        self.assertAlmostEqual(sum(kept.values()), 1)
        self.assertEqual(nucleus([3, 2, 1], 1, 0.5), {0: 1})
        with self.assertRaises(ValueError):
            nucleus([1], 0, 1)

    def test_top_p_at_a_decimal_boundary(self):
        logits = [log(p) for p in (0.7, 0.1, 0.1, 0.1)]
        for p, expected in ((0.8, 2), (0.8001, 3), (0.9, 3), (0.9001, 4)):
            with self.subTest(top_p=p):
                kept = nucleus(logits, 1, p)
                self.assertEqual(list(kept), list(range(expected)))
                self.assertAlmostEqual(sum(kept.values()), 1)
        self.assertEqual(len(nucleus([0] * 10, 1, 0.8)), 8)

    def test_long_equal_probability_prefix(self):
        for threshold, size in ((0.8, 8000), (0.8001, 8001), (1, 10000)):
            with self.subTest(top_p=threshold):
                kept = nucleus([0] * 10000, 1, threshold)
                self.assertEqual(list(kept), list(range(size)))
                self.assertAlmostEqual(sum(kept.values()), 1)

    def test_top_p_one_keeps_tiny_positive_candidates(self):
        kept = nucleus([0, -40], 1, 1)
        self.assertGreater(kept[1], 0)

    def test_teaching_signals(self):
        sample = ["题目", "回答", "18"]
        self.assertEqual(len(targets(sample, 1)), 2)
        self.assertEqual(targets(sample, 2), [(sample[:2], "18")])
        self.assertEqual(
            judge([{"amount": 80}, {"amount": "18"}, {"amount": 18}], 18), [0, 0, 1]
        )
