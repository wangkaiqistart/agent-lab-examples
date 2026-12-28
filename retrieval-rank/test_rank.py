import unittest

from rank import bm25, metrics, rrf_fuse, vector_rank, verify


class Rank(unittest.TestCase):
    def test_word_match(self):
        self.assertEqual(bm25(["登录"], {"A": ["支付"], "B": ["登录"]}), ["B"])
        self.assertEqual(bm25(["登录"], {"A": []}), [])
        self.assertEqual(bm25(["ttl"], {"A": ["ttl", "other"], "B": ["ttl"]}), ["B", "A"])

    def test_dimension(self):
        with self.assertRaises(ValueError):
            vector_rank([1], {"A": [2, 3]})

    def test_rank_not_score(self):
        ranking = rrf_fuse(["A", "B"], ["C", "B"])
        self.assertEqual([k for k, _ in ranking], ["B", "A", "C"])
        self.assertAlmostEqual(ranking[0][1], 2 / 62)
        self.assertEqual(ranking, rrf_fuse(["A", "A", "B"], ["C", "B"]))

    def test_tie_keeps_the_same_first_document(self):
        a, b = ["B", "A"], ["A", "B"]
        self.assertEqual(rrf_fuse(a, b), rrf_fuse(b, a))
        self.assertEqual(rrf_fuse(a, b)[0][0], "A")

    def test_missing(self):
        self.assertEqual(metrics(["A", "C", "C"], {"B"}, 3), (0, 0))
        self.assertEqual(metrics(["B", "C", "B"], {"B", "A"}, 3), (1, 0.5))

    def test_take_once(self):
        self.assertEqual(metrics(iter(["A"]), iter(["A", "B"]), 1), (1, 0.5))
        self.assertEqual(metrics(["A"], iter(["A", "B"]), 1), (1, 0.5))
        with self.assertRaises(ValueError):
            metrics(["A"], iter([]), 1)

    def test_right_index_wrong_claim(self):
        """引用编号和数值都对，为什么答案仍可能无依据？

        把登录时长 30 分钟用来回答支付时长，判定应为 unsupported。
        再分别测试越界编号和正确对象，确保三种结果能区分。
        """
        self.assertEqual(verify([("登录", 30)], 1, "支付", 30), "unsupported")
        self.assertEqual(verify([("登录", 30)], 0, "登录", 30), "out_of_range")
        self.assertEqual(verify([("登录", 30)], 1, "登录", 30), "supported")
