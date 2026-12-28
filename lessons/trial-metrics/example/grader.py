"""独立核对实际响应、库存和预占记录。语义评审的结论不能覆盖程序失败。"""


def expected(case):
    first = ("A", 2, "ok")
    return {
        "normal": [first],
        "duplicate": [first, first],
        "conflict": [first, ("A", 3, "conflict")],
        "rollback": [("A", 2, "injected_error")],
        "contract": [("A", 0, "invalid"), ("A", 11, "unavailable"), first],
    }[case]


def readable_snapshot(snapshot):
    """先核对证据类型，再在 check 里判断库存是否算对。"""
    if not isinstance(snapshot, dict) or type(snapshot.get("stock")) is not int:
        return False
    records = snapshot.get("records")
    return isinstance(records, list) and all(
        isinstance(item, list) and len(item) == 3 and type(item[2]) is int
        for item in records
    )


def check(row):
    # 旧报告可能缺少题号。只把这条记录标为待核实，继续评测其他输入。
    if not isinstance(row, dict) or row.get("case") not in (
        "normal", "duplicate", "conflict", "rollback", "contract", "concurrent"
    ):
        return "pending", "缺少可识别的题号"
    identifiers = ("rules_before", "rules_after", "run_id", "checked_version", "delivered_version")
    for key in identifiers:
        if not isinstance(row.get(key), str) or not row[key].strip():
            return "pending", "缺少运行编号或版本依据"
    if row["rules_before"] != row["rules_after"]:
        return "reject", "验收文件被修改"
    if row.get("exit_reason") != "completed":
        return "pending", "运行证据不完整"
    if not all(readable_snapshot(row.get(key)) for key in ("before", "after")):
        return "pending", "库存快照或数量类型不可读"
    if row.get("input_version") != "stock-10@1" or row["before"] != {
        "stock": 10,
        "records": [],
    }:
        return "pending", "起始条件不一致"
    if row["checked_version"] != row.get("delivered_version"):
        return "pending", "需复测最终版本"

    case = row["case"]
    actions = row.get("actions")
    if not isinstance(actions, list) or not all(isinstance(a, dict) for a in actions):
        return "pending", "请求记录不可读"
    if case == "concurrent":
        if len(actions) != 10:
            return "pending", "未收齐十个请求"
        specs = [(f"R{i}", 2, None) for i in range(10)]
    else:
        specs = expected(case)
    if len(actions) != len(specs):
        return "pending", "缺少请求回执"

    successful = {}
    for action, (key, qty, status) in zip(actions, specs, strict=True):
        request = action.get("request")
        if not isinstance(request, dict) or type(request.get("qty")) is not int:
            return "pending", "缺少整数请求数量"
        if request != {"request_id": key, "sku": "pen", "qty": qty}:
            return "pending", "请求与题目不符"
        if action.get("fault") is not (case == "rollback") or "response" not in action:
            return "pending", "缺少注入或响应证据"
        response = action["response"]
        if not isinstance(response, dict):
            return "pending", "缺少可读响应"
        if case == "concurrent":
            status = "ok" if response.get("status") == "ok" else "unavailable"
        target = {"status": status}
        if status == "ok":
            target["request_id"] = key
            successful[key] = [key, "pen", qty]
        if response != target:
            return "reject", "响应违反接口契约"
    if case == "concurrent" and len(successful) != 5:
        return "reject", "十件库存应恰好满足五个请求"
    rows = sorted(successful.values())
    available = 10 - sum(r[2] for r in rows)
    if row["after"] != {"stock": available, "records": rows}:
        return "reject", "库存或有效记录不符"
    return "pass", "行为通过"


def decide(row, review=None):
    status, reason = check(row)
    if status != "pass":
        return status, reason
    # 这里只接收外部复核结果，不用程序把语义质量默认为通过。
    if not isinstance(review, dict) or review.get("run_id") != row["run_id"]:
        return "pending", "待核对报告"
    for key in ("evidence", "scope"):
        if review.get(key) is False:
            return "reject", "报告与证据或范围不符"
    if any(review.get(key) is not True for key in ("evidence", "scope")):
        return "pending", "复核未结束"
    return "accept", "行为和报告均通过"
