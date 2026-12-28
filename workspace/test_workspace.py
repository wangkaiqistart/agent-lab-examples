from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from workspace import execute, read_report


class WorkspaceTests(TestCase):
    def test_ok(self):
        self.assertEqual(execute("ok"), {"exit": 0, "export": "accepted", "removed": True})

    def test_missing(self):
        """进程正常退出却没有报告，执行环境算交付成功吗？

        跳过报告生成，退出码为零但导出结果为 missing，临时目录仍要回收。
        再提供一份损坏报告，导出结果应改为 invalid。
        """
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

    def test_report_schema_and_size_boundary(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            report = root / "report.json"
            for data in (
                '{"passed":1}',
                '{"passed":false}',
                '{"passed":false,"passed":true}',
                '{"passed":true,"passed":true}',
                '{"passed":true,"failed":0}',
                "[]",
            ):
                report.write_text(data)
                self.assertEqual(read_report(root), "invalid")
            report.write_text('{"passed":true}'.ljust(4096))
            self.assertEqual(read_report(root), "accepted")

    def test_report_symlink_is_not_an_export(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            original = root / "sample.json"
            original.write_text('{"passed":true}')
            (root / "report.json").symlink_to(original)
            self.assertEqual(read_report(root), "missing")
