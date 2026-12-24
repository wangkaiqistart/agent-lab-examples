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
        self.start(limit=1, cut="after_send")
        self.assertEqual(self.start(limit=999), "budget_exhausted")
        self.send.assert_called_once()

    def test_zero_budget(self):
        self.assertEqual(self.start(limit=0), "budget_exhausted")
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

    def test_handler_error_does_not_trigger_retry(self):
        self.send.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.start()
        self.assertEqual(self.start(), "needs_review")
        self.send.assert_called_once()


if __name__ == "__main__":
    unittest.main()
