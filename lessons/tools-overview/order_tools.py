from unittest import TestCase

test = TestCase()

orders = {"A": {"owner": "小张", "state": "待发货"}}
reads = []

def execute(call, user, confirmed=None):
    order = call.get("order")
    if not isinstance(order, str) or not order.strip():
        return {"id": call["id"], "status": "参数错误"}
    reads.append(order)
    item = orders.get(order)
    result = {"id": call["id"], "status": "拒绝"}
    if not item or item["owner"] != user:
        return result
    if call["name"] == "query":
        result["status"] = item["state"]
    if (call["name"] == "cancel" and confirmed == (user, call["order"])
            and item["state"] == "待发货"):
        item["state"] = result["status"] = "已取消"
    return result


for index, missing in enumerate(({}, {"order": "   "})):
    invalid = {"id": f"bad-{index}", "name": "cancel", **missing}
    test.assertEqual(execute(invalid, "小张"), {"id": invalid["id"], "status": "参数错误"})
    test.assertEqual(reads, [])
    test.assertEqual(orders["A"]["state"], "待发货")
query = {"id": "r1", "name": "query", "order": "A"}
cancel = {**query, "id": "r2", "name": "cancel", "approved": True}
test.assertEqual(execute(query, "小张"), {"id": "r1", "status": "待发货"})
test.assertEqual(execute({**query, "id": "other"}, "小李"), {"id": "other", "status": "拒绝"})
test.assertEqual(execute(cancel, "小张"), {"id": "r2", "status": "拒绝"})
wrong = execute({**cancel, "id": "wrong"}, "小张", confirmed=("小张", "B"))
test.assertEqual(wrong, {"id": "wrong", "status": "拒绝"})
test.assertEqual(orders["A"]["state"], "待发货")
answer = execute({**cancel, "id": "r3"}, "小张", confirmed=("小张", "A"))
test.assertEqual(answer, {"id": "r3", "status": "已取消"})
test.assertEqual(orders["A"]["state"], "已取消")
again = execute({**cancel, "id": "r4"}, "小张", confirmed=("小张", "A"))
test.assertEqual(again, {"id": "r4", "status": "拒绝"})
print("查到待发货｜越权请求被拒绝｜确认后取消")
