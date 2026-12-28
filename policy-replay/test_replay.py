import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import CATALOG, CLIENT, date, load, select_evidence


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

    def test_inclusive_cutoff(self):
        from datetime import timedelta

        last_day = date(2024, 12, 31)
        self.assertEqual(CATALOG["P-old"].end, last_day + timedelta(days=1))
        self.assertEqual(CATALOG["P-current"].start, CATALOG["P-old"].end)
        self.assertEqual(select_evidence(self.keys, last_day, list(CLIENT)), "P-old")
        self.assertIsNone(select_evidence(self.keys, last_day, ("华北", "零售", "标准")))
        for client in (None, ("  ", "零售", "标准"), "三个字"):
            with self.assertRaises(ValueError):
                select_evidence(self.keys, last_day, client)

    def test_incomplete_trace_is_not_an_empty_search(self):
        a, b = map(json.loads, self.path.read_text().splitlines())
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.jsonl"
            for rows in [
                (a,),
                (a, {}),
                (a, dict(b, run_id="other")),
                (a, dict(b, status=504)),
                (a, dict(b, candidates=None)),
                (a, dict(b, candidates=["missing"])),
            ]:
                path.write_text("\n".join(json.dumps(r) for r in rows))
                with self.assertRaises(ValueError):
                    load(path)
            path.write_text("\n".join(json.dumps(r) for r in (a, dict(b, candidates=[]))))
            self.assertEqual(load(path), [])

    def test_conflicting_status_is_not_a_successful_search(self):
        first, last = self.path.read_text().splitlines()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.jsonl"
            for key, value in [("status", 504), ("candidates", []), ("run_id", "other")]:
                prefix = json.dumps({key: value})[:-1]
                path.write_text(first + "\n" + prefix + "," + last[1:])
                with self.assertRaises(ValueError):
                    load(path)
