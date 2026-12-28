from unittest import TestCase

test = TestCase()

ledger = {}
writes = []


def lookup(call_id, key, allowed):
    if not allowed:
        return call_id, "未授权"
    return call_id, ledger.get(key, "待核对")


def refund(call_id, key, allowed, *, timeout=False):
    if not allowed:
        return call_id, "未授权"
    if key in ledger:
        return call_id, ledger[key]
    writes.append(key)
    ledger[key] = "已退款"
    return call_id, "未知" if timeout else "已退款"


test.assertEqual(lookup("check", "R7-1", True), ("check", "待核对"))
test.assertEqual(refund("a", "R7-1", False), ("a", "未授权"))
test.assertFalse(writes)
test.assertFalse(ledger)
test.assertEqual(refund("b", "R7-1", True, timeout=True), ("b", "未知"))
test.assertEqual(lookup("c", "R7-1", True), ("c", "已退款"))
test.assertEqual(lookup("private", "R7-1", False), ("private", "未授权"))
test.assertEqual(writes, ["R7-1"])
# 同一订单的第二笔申请独立受理。第一笔重复送达也只记一次。
test.assertEqual(refund("d", "R7-2", True), ("d", "已退款"))
test.assertEqual(refund("e", "R7-1", True), ("e", "已退款"))
test.assertEqual(writes, ["R7-1", "R7-2"])
print("两笔独立申请的记录", writes)
# 末行只汇总 R7-1 提交超时和随后查询的结果。
print("首次回执超时｜再次查询已退款｜仅一笔记录")
