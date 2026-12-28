from unittest import TestCase

test = TestCase()

receipts = {}
balances = {("u1", "A"): 1000}
# 同一笔申请 R1 重新获批，票据号和到期时间可以变，申请键不变。
approvals = {
    "P1": (("R1", "u1", "A", 300), 10),
    "P2": (("R1", "u1", "A", 300), 20),
}

def refund(user, order, cents, ticket, now, allowed, *, request_key):
    if allowed is not True or (user, order) not in balances:
        return "DENIED"
    if type(cents) is not int or cents <= 0 or not isinstance(request_key, str) or not request_key.strip():
        return "INVALID"
    key = (user, request_key)
    intent = (request_key, user, order, cents)
    # 已受理的申请仅读回执，不再消费新票据或重新扣款。
    if key in receipts:
        return "REPLAY" if receipts[key] == intent else "CONFLICT"
    if cents > balances[user, order]:
        return "INSUFFICIENT"
    approved, expires = approvals.get(ticket, (None, 0))
    if approved != intent or now >= expires:
        return "REVIEW"
    balances[user, order] -= cents
    receipts[key] = intent
    return "OK"

test.assertEqual(refund("u1", "A", 300, "P1", 9, False, request_key="R1"), "DENIED")
test.assertEqual(refund("u2", "A", 300, "P1", 9, True, request_key="R1"), "DENIED")
test.assertEqual(refund("u1", "A", 300, "P1", 10, True, request_key="R1"), "REVIEW")
test.assertEqual(refund("u1", "A", 300, "P1", 9, True, request_key="R1"), "OK")
test.assertEqual(refund("u1", "A", 300, "P1", 9, True, request_key="R1"), "REPLAY")
test.assertEqual(refund("u1", "A", 300, "P2", 11, True, request_key="R1"), "REPLAY")
test.assertEqual(refund("u1", "A", 300, "P2", 11, True, request_key="R2"), "REVIEW")
test.assertEqual(refund("u1", "A", 100, "P1", 9, True, request_key="R1"), "CONFLICT")
test.assertEqual(refund("u1", "A", 300, "P2", 11, False, request_key="R1"), "DENIED")
test.assertEqual(len(receipts), 1)
test.assertEqual(balances["u1", "A"], 700)
remaining = balances["u1", "A"]
print(f"受理记录 {len(receipts)} 笔，剩余可退 {remaining} 分")
