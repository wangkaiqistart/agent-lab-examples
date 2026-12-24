from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from workspace import execute, read_report


class WorkspaceTests(TestCase):
    def test_ok(self):
        self.assertEqual(execute("ok"), {"exit": 0, "export": "accepted", "removed": True})

    def test_missing(self):
        self.assertEqual(execute("skip"), {"exit": 0, "export": "missing", "removed": True})
        self.assertEqual(execute("malformed")["export"], "invalid")

    def test_fail(self):
        self.assertEqual(execute("fail"), {"exit": 1, "export": "not_run", "removed": True})
        with self.assertRaises(ValueError):
            execute("other")

    def test_oversize(self):
        with TemporaryDirectory() as d:
            (Path(d) / "report.json").write_text(" " * 4097)
            self.assertEqual(read_report(Path(d)), "oversize")
