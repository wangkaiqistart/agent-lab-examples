import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import CLIENT, date, load, select_evidence


class Replay(unittest.TestCase):
    def setUp(self):
        self.path = Path(__file__).with_name("events.jsonl")
        self.keys = load(self.path)

    def test_switch(self):
        """固定候选后，只改变日期，证据会在什么时候切换？

        在生效日比较旧逻辑和新逻辑，分别得到 P-old 与 P-current。
        前一天仍选旧政策，两版都过期后应返回空结果。
        """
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
