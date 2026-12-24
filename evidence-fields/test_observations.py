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

    def test_conflict(self):
        rows = sample()
        rows[0]["field"] = "received"
        self.assertEqual(review(rows), ("needs_review", 18))
        rows[1]["field"] = "received"
        self.assertEqual(review(rows), ("conflict", None))
