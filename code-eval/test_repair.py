import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from repair import CHECK, NEW, OLD, Repair


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.task = Repair(self.tmp.name)

    def test_no_change_before_approval(self):
        self.task.start()
        self.assertEqual(self.task.resume("other"), "waiting")
        self.assertEqual(self.task.source.read_text(), OLD)
        self.assertFalse(self.task.report.exists())
        self.task.check.write_text("改动测试")
        self.assertEqual(self.task.resume(), "review")

    def test_recovery_after_write(self):
        digest = self.task.start()
        self.assertEqual(self.task.resume(digest, cut=True), "interrupted")
        self.assertEqual(self.task.source.read_text(), NEW)
        original = Path.write_text
        targets = []

        def traced_write(path, *args, **kwargs):
            targets.append(path)
            return original(path, *args, **kwargs)

        with patch.object(Path, "write_text", traced_write):
            self.assertEqual(Repair(self.tmp.name).resume(), "done")
            self.assertEqual(self.task.resume(), "already_done")
        self.assertNotIn(self.task.source, targets)
        self.assertEqual(self.task.check.read_text(), CHECK)
        self.assertEqual(self.task.load()["left"], 0)
        self.task.report.write_text("换成无效报告")
        self.assertEqual(self.task.resume(), "review")

    def test_budget_not_reset(self):
        digest = self.task.start(budget=2)
        self.assertEqual(self.task.resume(digest), "exhausted")
        self.assertEqual(Repair(self.tmp.name).resume(), "exhausted")
        self.assertFalse(self.task.report.exists())

    def test_regression_failure(self):
        digest = self.task.start()
        with patch.object(self.task, "run_checks", return_value=[10]):
            self.assertEqual(self.task.resume(digest), "failed")
        self.assertEqual(self.task.load()["history"][-1]["failed"], [10])
        self.assertFalse(self.task.report.exists())

    def test_drift(self):
        digest = self.task.start()
        self.task.source.write_text("另一个人修改了它")
        self.assertEqual(self.task.resume(digest), "review")
        self.assertEqual(self.task.source.read_text(), "另一个人修改了它")
