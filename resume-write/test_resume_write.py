import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from resume_write import publish, run


class ResumeTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "tasks.db"
        self.send = Mock(wraps=publish)

    def start(self, job="R7", text="修订会话", **options):
        with closing(sqlite3.connect(self.path)) as db:
            return run(db, job, text, send=self.send, **options)

    def test_finished_stays_finished(self):
        self.assertEqual(self.start(), "completed")
        self.assertEqual(self.start(), "already_done")
        self.send.assert_called_once()

    def test_reopen_after_commit(self):
        """业务已经写入，检查点却还显示结果不明，重启后要再发一次吗？

        在发送后中断并重开 SQLite，先核对业务行和 uncertain 状态。
        恢复后任务完成，而发送函数在两次启动中合计只调用一次。
        """
        self.assertEqual(self.start(cut="after_send"), "interrupted")
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(
                db.execute("SELECT * FROM posted").fetchall(), [("R7", "修订会话")]
            )
            self.assertEqual(db.execute("SELECT phase FROM tasks").fetchone(), ("uncertain",))
        self.assertEqual(self.start(), "completed")
        self.send.assert_called_once()

    def test_no_receipt(self):
        self.start(cut="before_send")
        self.assertEqual(self.start(), "needs_review")
        self.send.assert_not_called()

    def test_wrong_receipt(self):
        self.start(cut="after_send")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE posted SET body='其他人的内容'")
        self.assertEqual(self.start(), "needs_review")
        self.send.assert_called_once()

    def test_budget_survives_restart(self):
        self.assertEqual(self.start(limit=1, cut="after_send"), "interrupted")
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(
                db.execute("SELECT * FROM posted").fetchall(), [("R7", "修订会话")]
            )
            self.assertEqual(
                db.execute("SELECT phase,left_steps FROM tasks").fetchone(), ("uncertain", 0)
            )
        self.assertEqual(self.start(limit=999), "budget_exhausted")
        self.send.assert_called_once()

    def test_zero_budget(self):
        self.assertEqual(self.start(limit=0), "budget_exhausted")
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT * FROM posted").fetchall(), [])
            self.assertEqual(
                db.execute("SELECT phase,left_steps FROM tasks").fetchone(), ("new", 0)
            )
        self.send.assert_not_called()

    def test_reuse_with_changed_body(self):
        self.start(cut="after_send")
        with self.assertRaises(ValueError):
            self.start(text="另一份说明")
        self.send.assert_called_once()

    def test_receipt_is_scoped_to_job(self):
        self.start()
        self.start(job="R8", cut="before_send")
        self.assertEqual(self.start(job="R8"), "needs_review")
        self.send.assert_called_once()

    def test_bad_balance_after_reopen_stops_before_any_change(self):
        self.start(limit=0)
        for phase in ("new", "uncertain", "done"):
            for balance in (-1, 1.5, None, "broken", 2**53):
                with self.subTest(phase=phase, balance=balance):
                    with closing(sqlite3.connect(self.path)) as db, db:
                        db.execute("UPDATE tasks SET phase=?, left_steps=?", (phase, balance))
                    with self.assertRaisesRegex(ValueError, "存档"):
                        self.start(limit=999)
                    with closing(sqlite3.connect(self.path)) as db:
                        row = db.execute("SELECT phase, left_steps FROM tasks").fetchone()
                        self.assertEqual(row, (phase, balance))
                        self.assertEqual(db.execute("SELECT * FROM posted").fetchall(), [])
        self.send.assert_not_called()

    def test_task_and_budget_types(self):
        for key, invalid in (("job", None), ("text", 1), ("limit", True), ("limit", 2**53)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.start(**{key: invalid})
        self.send.assert_not_called()

    def test_handler_error_does_not_trigger_retry(self):
        self.send.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.start()
        self.assertEqual(self.start(), "needs_review")
        self.send.assert_called_once()


if __name__ == "__main__":
    unittest.main()
