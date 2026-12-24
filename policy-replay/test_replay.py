import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import CLIENT, date, load, select_evidence


class Replay(unittest.TestCase):
    def setUp(self):
        self.path = Path(__file__).with_name("events.jsonl")
        self.keys = load(self.path)

    def test_switch(self):
        day = date(2025, 1, 1)
        self.assertEqual(select_evidence(self.keys, day, CLIENT, legacy=True), "P-old")
        self.assertEqual(select_evidence(self.keys, day, CLIENT), "P-current")
        self.assertEqual(select_evidence(self.keys, date(2024, 12, 31), CLIENT), "P-old")
        self.assertIsNone(select_evidence(self.keys, date(2026, 1, 1), CLIENT))

    def test_missing_scope(self):
        with self.assertRaises(ValueError):
            select_evidence(self.keys, date(2025, 1, 1), ("", "零售", "标准"))

    def test_pairing(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "mismatch.jsonl"
            path.write_text(self.path.read_text().replace("c2", "another", 1))
            with self.assertRaises(ValueError):
                load(path)
