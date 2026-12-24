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

    def test_missing(self):
        self.assertEqual(metrics(["A", "C", "C"], {"B"}, 3), (0, 0))
        self.assertEqual(metrics(["B", "C", "B"], {"B", "A"}, 3), (1, 0.5))

    def test_right_index_wrong_claim(self):
        self.assertEqual(verify([("登录", 30)], 1, "支付", 30), "unsupported")
        self.assertEqual(verify([("登录", 30)], 0, "登录", 30), "out_of_range")
        self.assertEqual(verify([("登录", 30)], 1, "登录", 30), "supported")
