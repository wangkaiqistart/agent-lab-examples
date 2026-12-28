import unittest
from unittest.mock import patch
from change import PriceDesk


class ChangeTest(unittest.TestCase):
    def setUp(self):
        self.desk = PriceDesk()
        self.key = self.desk.stage("sku-1", 900)

    def test_gate(self):
        desk = self.desk
        with self.assertRaises(ValueError):
            desk.stage("missing", 900)
        self.assertEqual(desk.confirm("unknown"), "unknown")
        self.assertEqual(desk.apply(self.key), "pending")
        desk.floor = 950
        self.assertEqual(desk.confirm(self.key), "blocked")
        self.assertEqual((desk.writes, desk.prices["sku-1"]), (0, 1000))

    def test_receipt(self):
        self.assertEqual(self.desk.confirm(self.key), "applied")
        self.assertEqual(self.desk.confirm(self.key), "already_applied")
        self.assertEqual(self.desk.seen[self.key], ("sku-1", 900, "applied"))
        self.assertEqual(self.desk.writes, 1)

    def test_interrupted(self):
        with patch.object(self.desk, "apply", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                self.desk.confirm(self.key)
        self.assertFalse(self.desk.approvals)
        self.assertEqual(self.desk.apply(self.key), "pending")
