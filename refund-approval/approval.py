"""内存退款实验。身份取自会话，申请键由宿主管理，模型只提议参数。"""

from dataclasses import dataclass
from itertools import product
from threading import Lock


@dataclass(frozen=True)
class Request:
    tenant: str
    user: str
    key: str
    order: str
    amount: int
    reason: str = "差旅取消"


def before_tool_call(req, mode, available):
    """调用方由 Host 提供。
    模型只能填订单和金额等业务参数，不能写入权限或审批状态。"""
    if (
        type(req.amount) is not int
        or req.amount <= 0
        or not all(
            isinstance(value, str) and value.strip()
            for value in (req.tenant, req.user, req.key, req.order, req.reason)
        )
    ):
        return "INVALID_ARGUMENT"
    if mode == "plan":
        return "PLAN_MODE_DENIED"
    if mode != "refund":
        return "PERMISSION_DENIED"
    if req.amount > available:
        return "BUSINESS_RULE_DENIED"
    return None


class ApprovalStore:
    def __init__(self):
        self.tickets = {}
        self.receipts = {}
        self.audit = []
        self.calls = 0
        self.lock = Lock()
        self.balances = {("shop", "user", "O7"): 399}

    def approve(self, ticket, req, expiry):
        """只供测试中的人工批准步骤使用，工具定义里不提供此操作。"""
        with self.lock:
            if not ticket or ticket in self.tickets:
                raise ValueError("票据编号不能复用")
            self.tickets[ticket] = (req, expiry, False)

    def consume(self, ticket, req, now):
        # 本方法在 invoke 的锁内执行。参数发生漂移不消耗原始票据。
        saved = self.tickets.get(ticket)
        if not saved:
            return False
        approved, expiry, used = saved
        if used or approved != req or now >= expiry:
            return False
        self.tickets[ticket] = (req, expiry, True)
        return True

    def invoke(self, req, ticket, mode, now, *, lose_reply=False):
        """同键同参数可读回旧受理状态，改金额必须拒绝。
        写入成功但回执丢失时仅发起核对。"""
        with self.lock:
            resource = (req.tenant, req.user, req.order)
            key = (req.tenant, req.user, req.key)

            def record(reason):
                # 不在审计或模型结果里回显退款理由和票据。
                self.audit.append((req.tenant, req.key, reason))
                return reason

            # 即使查询旧回执，也要先验证当前权限。已受理的请求不能再扣余额。
            denied = before_tool_call(req, mode, 399)
            if denied:
                return record(denied)
            if resource not in self.balances:
                return record("OUT_OF_SCOPE")
            if key in self.receipts:
                return record(
                    "ALREADY_ACCEPTED" if self.receipts[key] == req else "KEY_CONFLICT"
                )
            if req.amount > self.balances[resource]:
                return record("BUSINESS_RULE_DENIED")
            if not self.consume(ticket, req, now):
                return record("APPROVAL_REQUIRED")

            self.calls += 1
            self.balances[resource] -= req.amount
            self.receipts[key] = req
            return record("UNKNOWN" if lose_reply else "ACCEPTED")


def sample(amount):
    return Request("shop", "user", "R7", "O7", amount)


def matrix():
    for mode, amount, approved in product(
        ["refund", "plan", "none"], [30, 300, 400], [30, 300, None]
    ):
        store = ApprovalStore()
        if approved:
            store.approve("permit", sample(approved), 10)
        outcome = store.invoke(sample(amount), "permit", mode, 0)
        yield (mode, amount, approved, outcome, store.calls)


if __name__ == "__main__":
    rows = list(matrix())
    print("组合", len(rows), "实际受理", sum(row[-1] for row in rows))
    s = ApprovalStore()
    s.approve("permit", sample(30), 10)
    for amount in (300, 30, 30, 300):
        print(
            amount,
            s.invoke(sample(amount), "permit", "refund", 0, lose_reply=True),
            "处理次数",
            s.calls,
        )
