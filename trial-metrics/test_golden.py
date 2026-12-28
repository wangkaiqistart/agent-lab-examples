import unittest

from golden import CASES, metrics


class Scores(unittest.TestCase):
    def test_denominators(self):
        self.assertEqual(
            metrics(CASES),
            {
                "任务": (2, 4),
                "选择": (3, 4),
                "有调用的选择": (2, 3),
                "无依据": (2, 4),
                "引用": (2, 4),
            },
        )
        self.assertIsNone(metrics(CASES[1:2])["引用"])
        self.assertIsNone(metrics([])["任务"])
        with self.assertRaises(ValueError):
            metrics(CASES * 2)
