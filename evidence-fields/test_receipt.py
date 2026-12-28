"""回单复核的输入、前置检查、重新打开数据库和重试。"""

import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from observations import sample
from receipt import ReviewTask, inspect_receipt


class ReceiptFlow(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "queue.sqlite"
        self.action = {"tool": "check_receipt", "waybill": "W1"}
        self.task = ReviewTask("T1", "W1", "alice", can_read=True, can_submit=True)
        self.read = Mock(return_value=("v1", self.rows(18)))

    def rows(self, quantity):
        photo = dict(sample()[0], tenant="T1", waybill="W1", unit="箱")
        return [photo, dict(photo, source="receipt", field="received", value=quantity)]

    def run_case(self, **changes):
        request = dict(task=self.task, action=self.action, read=self.read, queue=self.db)
        return inspect_receipt(**(request | changes))

    def read_back(self):
        db = sqlite3.connect(self.db)
        try:
            return db.execute(
                "SELECT tenant, waybill, revision, quantity, operator FROM queue"
            ).fetchall()
        finally:
            db.close()

    def test_proposal_never_grants_permission(self):
        cases = [
            {"action": dict(self.action, confirmed=True)},
            {"action": dict(self.action, tool="post_received")},
            {"action": dict(self.action, waybill="W2")},
            {"task": ReviewTask("T1", "W1", "alice", can_read=False)},
        ]
        for changed in cases:
            with self.subTest(change=changed):
                self.assertEqual(self.run_case(**changed), ("denied", None))
        self.read.assert_not_called()
        self.assertFalse(self.db.exists())

    def test_scope_mismatch_rejects_whole_batch(self):
        for key, value in [("waybill", "W2"), ("tenant", "T2"), ("unit", "件")]:
            with self.subTest(key=key):
                rows = self.rows(18)
                rows[0][key] = value
                self.read.return_value = ("v1", rows)
                self.assertEqual(self.run_case(), ("invalid_evidence", None))
        self.assertFalse(self.db.exists())

    def test_unknown_differs_from_zero(self):
        self.read.return_value = ("v1", self.rows(18)[:1])
        self.assertEqual(self.run_case(), ("needs_review", None))
        self.read.return_value = ("v2", self.rows(0))
        status, ticket = self.run_case()
        self.assertEqual((status, ticket.quantity), ("needs_review", 0))
        self.assertFalse(self.db.exists())

    def test_change_invalidates_confirmation(self):
        _, ticket = self.run_case()
        for version, number in [("v2", 18), ("v1", 19)]:
            self.read.return_value = (version, self.rows(number))
            self.assertEqual(self.run_case(confirmed=ticket), ("stale", None))
        self.assertFalse(self.db.exists())

    def test_new_conflict_blocks_handoff(self):
        _, ticket = self.run_case()
        rows = self.rows(18) + self.rows(16)[1:]
        self.read.return_value = ("v2", rows)
        self.assertEqual(self.run_case(confirmed=ticket), ("conflict", None))
        self.assertFalse(self.db.exists())

    def test_retry_checks_operator_and_permissions(self):
        _, ticket = self.run_case()
        other = ReviewTask("T1", "W1", "bob", can_read=True, can_submit=True)
        self.assertEqual(self.run_case(task=other, confirmed=ticket), ("stale", None))
        revoked = ReviewTask("T1", "W1", "alice", can_read=True, can_submit=False)
        self.assertEqual(self.run_case(task=revoked, confirmed=ticket), ("denied", None))
        self.assertFalse(self.db.exists())

    def test_lost_reply_reopen_and_retry(self):
        _, ticket = self.run_case()
        self.assertEqual(self.run_case(confirmed=ticket), ("queued", ticket))
        self.assertEqual(self.run_case(confirmed=ticket), ("already_queued", ticket))
        self.assertEqual(self.read.call_count, 3)
        self.assertEqual(self.read_back(), [("T1", "W1", "v1", 18, "alice")])

    def test_existing_record_is_not_a_blanket_success(self):
        _, first = self.run_case()
        self.run_case(confirmed=first)
        self.read.return_value = ("v1", self.rows(17))
        _, changed = self.run_case()
        self.assertEqual(self.run_case(confirmed=changed), ("conflict", None))
        self.assertEqual(self.read_back(), [("T1", "W1", "v1", 18, "alice")])

    def test_malformed_tool_response_blocks_handoff(self):
        _, ticket = self.run_case()
        for malformed in (
            None,
            (),
            ("v1",),
            ("v1", [], {}),
            {"v1": []},
            ("v1", None),
            (" ", []),
        ):
            with self.subTest(response=malformed):
                self.read.return_value = malformed
                self.assertEqual(self.run_case(confirmed=ticket), ("invalid_evidence", None))
        self.assertFalse(self.db.exists())

    def test_tool_timeout_cannot_create_a_ticket(self):
        self.read.side_effect = TimeoutError()
        self.assertEqual(self.run_case(), ("unknown", None))
        self.assertFalse(self.db.exists())

    def test_concurrent_clicks_hand_off_once(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        _, ticket = self.run_case()
        ready = Barrier(2)

        def confirm():
            ready.wait(timeout=5)
            return self.run_case(confirmed=ticket)[0]

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(confirm) for _ in range(2)]
        self.assertCountEqual([r.result() for r in results], ["queued", "already_queued"])
        self.assertEqual(self.read_back(), [("T1", "W1", "v1", 18, "alice")])

    def test_invalid_confirmation_and_storage_limit(self):
        from dataclasses import replace

        for bad in (True, "true", 1):
            self.assertEqual(self.run_case(confirmed=bad), ("stale", None))
        self.read.return_value = ("v1", self.rows(1))
        _, one = self.run_case()
        self.assertEqual(self.run_case(confirmed=replace(one, quantity=True)), ("stale", None))
        self.read.return_value = ("v1", self.rows(2**63))
        self.assertEqual(self.run_case(), ("invalid_evidence", None))
        self.assertFalse(self.db.exists())
