orders = {"A": {"owner": "小张", "state": "待发货"}}

def execute(call, user, confirmed=None):
    order = call.get("order")
    if not isinstance(order, str) or not order.strip():
        return {"id": call["id"], "status": "参数错误"}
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

for missing in ({}, {"order": "   "}):
    invalid = {"id": "r0", "name": "cancel", **missing}
    assert execute(invalid, "小张") == {"id": "r0", "status": "参数错误"}
    assert orders["A"]["state"] == "待发货"
query = {"id": "r1", "name": "query", "order": "A"}
cancel = {**query, "id": "r2", "name": "cancel", "approved": True}
assert execute(query, "小张") == {"id": "r1", "status": "待发货"}
assert execute(query, "小李")["status"] == "拒绝"
assert execute(cancel, "小张")["status"] == "拒绝"
assert orders["A"]["state"] == "待发货"
answer = execute({**cancel, "id": "r3"}, "小张", confirmed=("小张", "A"))
assert answer == {"id": "r3", "status": "已取消"}
print("查到待发货｜越权请求被拒绝｜确认后取消")
