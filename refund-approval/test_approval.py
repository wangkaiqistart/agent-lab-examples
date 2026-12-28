import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from approval import ApprovalStore, matrix, sample


class TestApproval(unittest.TestCase):
    def setUp(self):
        self.store = ApprovalStore()
        self.req = sample(30)
        self.store.approve("yes", self.req, 10)

    def submit(self, **changes):
        return self.store.invoke(replace(self.req, **changes), "yes", "refund", 1)

    def test_matrix(self):
        rows = list(matrix())
        self.assertEqual(len(rows), 27)
        self.assertEqual([(r[1], r[2]) for r in rows if r[-1]], [(30, 30), (300, 300)])

    def test_changed(self):
        for change in ({"amount": 300}, {"reason": "改理由"}, {"key": "R8"}):
            self.assertEqual(self.submit(**change), "APPROVAL_REQUIRED")
        self.assertEqual(self.store.calls, 0)
        self.assertEqual(self.submit(), "ACCEPTED")
        self.assertEqual(self.submit(amount=300), "KEY_CONFLICT")

    def test_scope(self):
        self.assertEqual(self.submit(user="other"), "OUT_OF_SCOPE")
        self.assertEqual(self.submit(tenant="other"), "OUT_OF_SCOPE")
        self.assertEqual(self.submit(amount=True), "INVALID_ARGUMENT")

    def test_expiry(self):
        self.assertEqual(self.store.invoke(self.req, "yes", "refund", 10), "APPROVAL_REQUIRED")
        self.assertEqual(self.store.calls, 0)

    def test_timeout_and_auth(self):
        self.assertEqual(
            self.store.invoke(self.req, "yes", "refund", 1, lose_reply=True), "UNKNOWN"
        )
        self.assertEqual(self.store.invoke(self.req, "yes", "plan", 2), "PLAN_MODE_DENIED")
        self.assertEqual(self.submit(), "ALREADY_ACCEPTED")
        self.assertEqual(self.store.calls, 1)
        self.assertNotIn(self.req.reason, str(self.store.audit))

    def test_race(self):
        """两个执行者同时提交同一份审批凭据，会受理两次退款吗？

        不预设谁先完成。
        两次结果应各有一个 ACCEPTED 和 ALREADY_ACCEPTED，处理器调用与受理记录均只有一次。
        只检查两个返回码会漏掉重复写入。
        """
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: self.submit(), range(2)))
        self.assertCountEqual(outcomes, ["ACCEPTED", "ALREADY_ACCEPTED"])
        self.assertEqual(self.store.calls, 1)
        self.assertEqual(len(self.store.receipts), 1)
        self.assertEqual(self.store.balances["shop", "user", "O7"], 369)

    def test_new_ticket_does_not_create_another_request(self):
        self.assertEqual(self.submit(), "ACCEPTED")
        self.store.approve("renewed", self.req, 20)
        self.assertEqual(
            self.store.invoke(self.req, "renewed", "refund", 11), "ALREADY_ACCEPTED"
        )
        other = replace(self.req, key="R8")
        self.assertEqual(self.store.invoke(other, "renewed", "refund", 11), "APPROVAL_REQUIRED")
        self.assertEqual((self.store.calls, len(self.store.receipts)), (1, 1))
        self.assertEqual(self.store.balances["shop", "user", "O7"], 369)

    def test_balance(self):
        self.assertEqual(self.submit(), "ACCEPTED")
        self.store.approve("again", replace(self.req, key="R8", amount=380), 10)
        self.assertEqual(
            self.store.invoke(replace(self.req, key="R8", amount=380), "again", "refund", 1),
            "BUSINESS_RULE_DENIED",
        )
        self.assertEqual(self.store.calls, 1)

    def test_second_application_needs_its_own_approval(self):
        self.assertEqual(self.submit(), "ACCEPTED")
        next_req = replace(self.req, key="R8")
        self.assertEqual(self.submit(key="R8"), "APPROVAL_REQUIRED")
        self.store.approve("second", next_req, 20)
        self.assertEqual(self.store.invoke(next_req, "second", "refund", 11), "ACCEPTED")
        self.assertEqual((self.store.calls, len(self.store.receipts)), (2, 2))
        self.assertEqual(self.store.balances["shop", "user", "O7"], 339)
