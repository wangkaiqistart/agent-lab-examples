import unittest

from observations import review, sample


class Evidence(unittest.TestCase):
    def test_same_number(self):
        rows = [dict(row, value=18) for row in sample()]
        self.assertEqual(review(rows), ("needs_review", None))

    def test_location(self):
        rows = sample()
        rows[1]["seconds"] = [8, 6]
        self.assertEqual(review(rows), ("invalid_evidence", None))

    def test_missing_or_unknown_header(self):
        """若其中一行无法确定字段，另一条有效候选也不能掩盖这个问题。"""
        known = dict(sample()[0], field="received")
        unknown = sample()[1]
        del unknown["field"]
        for row in (unknown, dict(unknown, field="recieved"), dict(unknown, field=[])):
            with self.subTest(row=row):
                self.assertEqual(review([known, row]), ("invalid_evidence", None))

    def test_bad_source_or_position(self):
        """来源为空、两种定位同时存在、坐标非法时，都无法可靠回到原位置。"""
        photo = sample()[0]
        for patch in (
            {"source": "  "},
            {"source": 1},
            {"seconds": [1, 2]},
            {"box_xyxy": [0, 0, True, 1]},
            {"box_xyxy": [0, 0, float("inf"), 1]},
            {"value": True},
        ):
            with self.subTest(patch=patch):
                self.assertEqual(review([{**photo, **patch}]), ("invalid_evidence", None))

    def test_missing_and_empty_are_distinct(self):
        """空数组表示没有观察。结构损坏时，应先修正输入再交给复核人。"""
        self.assertEqual(review([]), ("needs_review", None))
        for bad in (None, {}, [None], ["18"]):
            with self.subTest(bad=bad):
                self.assertEqual(review(bad), ("invalid_evidence", None))

    def test_conflict(self):
        """同一单据出现两个不同的实收候选，系统应选择哪一个？

        把第一条观察改为实收，得到待复核候选 18。
        再把第二条也改为实收，结果转为 conflict 并将结果中的候选置空，避免擅自选择较大数字。
        """
        rows = sample()
        rows[0]["field"] = "received"
        self.assertEqual(review(rows), ("needs_review", 18))
        rows[1]["field"] = "received"
        self.assertEqual(review(rows), ("conflict", None))

    def test_zero_received_is_evidence(self):
        row = dict(sample()[0], field="received", value=0)
        self.assertEqual(review([row]), ("needs_review", 0))
        for n in (False, "", -1, 0.5):
            self.assertEqual(review([dict(row, value=n)]), ("invalid_evidence", None))
