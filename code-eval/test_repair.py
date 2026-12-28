import json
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

    def test_bad_checkpoint_never_writes(self):
        approval = self.task.start()
        state = self.task.load()
        invalid = [None, [], {}, {k: v for k, v in state.items() if k != "left"}]
        for key, values in {
            "version": [True, 1.0, 2, None],
            "left": [True, -1, 1.5, "1", 2**53, None, 8],
            "changes": [True, -1, 1],
            "phase": [[], None, "unexpected", "verified"],
            "history": [[], None, [True], [{}], [{"event": "delivered"}]],
        }.items():
            invalid.extend({**state, key: val} for val in values)
        for text in ["{", "", *(json.dumps(item) for item in invalid)]:
            with self.subTest(text=text):
                self.task.point.write_text(text)
                with patch.object(Path, "write_text") as write:
                    self.assertEqual(self.task.resume(approval), "bad_checkpoint")
                    write.assert_not_called()
                self.assertEqual(self.task.source.read_text(), OLD)
                self.assertFalse(self.task.report.exists())

    def test_recovery_rejects_missing_files_or_broken_history(self):
        approval = self.task.start()
        self.task.source.unlink()
        self.assertEqual(self.task.resume(approval), "review")
        self.task.source.write_text(OLD)
        self.assertEqual(self.task.resume(approval, cut=True), "interrupted")
        point = self.task.load()
        point["history"].clear()
        self.task.point.write_text(json.dumps(point))
        self.assertEqual(self.task.resume(), "bad_checkpoint")
        self.assertFalse(self.task.report.exists())
        self.task.point.unlink()
        self.assertEqual(self.task.resume(), "bad_checkpoint")

    def test_failed_checks_do_not_gain_budget_on_resume(self):
        approval = self.task.start(budget=4)
        with patch.object(self.task, "run_checks", return_value=[20]):
            self.assertEqual(self.task.resume(approval), "failed")
        self.assertEqual(self.task.load()["left"], 1)
        self.assertEqual(self.task.resume(), "done")
        self.assertEqual(self.task.load()["left"], 0)
        self.assertEqual(self.task.resume(), "already_done")

    def test_drift(self):
        digest = self.task.start()
        self.task.source.write_text("另一个人修改了它")
        self.assertEqual(self.task.resume(digest), "review")
        self.assertEqual(self.task.source.read_text(), "另一个人修改了它")
