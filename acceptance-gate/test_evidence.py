from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from evidence import digest, observe, verdict


class EvidenceTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "sample.txt"
        self.path.write_text("fixed")
        self.old = observe(self.path, "边界")
        self.assertEqual(self.old.exit_code, 0)

    def test_cancelled(self):
        stop = observe(self.path, "边界", cancel=True)
        self.assertNotEqual(stop.exit_code, 0)
        self.assertEqual(verdict([self.old, stop], digest(self.path), ["边界"]), ["边界"])

    def test_mutation(self):
        """验证命令退出码为零，文件在验证期间变化，结果还有效吗？

        在命令返回后改写文件。
        前后摘要不同，验收仍列出缺少的边界验证。
        只有对当前文件重新执行，缺项才消失。
        """
        row = observe(self.path, "边界", after_run=lambda: self.path.write_text("fixed\n"))
        self.assertEqual(row.exit_code, 0)
        self.assertNotEqual(row.before, row.after)
        self.assertEqual(verdict([row], digest(self.path), ["边界"]), ["边界"])
        fresh = observe(self.path, "边界")
        self.assertEqual(verdict([row, fresh], digest(self.path), ["边界"]), [])

    def test_external_edit(self):
        self.path.write_text("older")
        self.assertEqual(
            verdict([self.old], digest(self.path), ["边界", "回归"]), ["边界", "回归"]
        )

    def test_fail(self):
        self.path.write_text("broken")
        row = observe(self.path, "边界")
        self.assertEqual(row.exit_code, 1)
        self.assertEqual(verdict([row], digest(self.path), ["边界"]), ["边界"])

    def test_only_the_latest_attempt_in_each_scope_counts(self):
        regression = observe(self.path, "回归")
        history = [self.old, regression]
        required = ["边界", "回归"]
        self.assertEqual(verdict(history, digest(self.path), iter(required)), [])
        history.append(observe(self.path, "边界", cancel=True))
        self.assertEqual(verdict(history, digest(self.path), required), ["边界"])
        with self.assertRaises(ValueError):
            verdict(history, digest(self.path), iter(()))
