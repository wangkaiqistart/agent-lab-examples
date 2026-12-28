ledger = {}
writes = []

def refund(call_id, key, allowed, *, timeout=False):
    if not allowed:
        return call_id, "未授权"
    if key in ledger:
        return call_id, ledger[key]
    writes.append(key)
    ledger[key] = "已退款"
    return call_id, "未知" if timeout else "已退款"

assert refund("a", "R7-1", False) == ("a", "未授权") and not writes
assert refund("b", "R7-1", True, timeout=True) == ("b", "未知")
assert refund("c", "R7-1", True) == ("c", "已退款")
assert writes == ["R7-1"]
# 同一订单的另一笔申请必须能正常受理。
assert refund("d", "R7-2", True) == ("d", "已退款")
assert writes == ["R7-1", "R7-2"]
print("两笔独立申请的记录", writes)
# 下面只汇总第一笔的两次调用。
print("首次回执超时｜再次查询已退款｜仅一笔记录")
