trace = []
def load():
    trace.append("load")
    return [("read", "orders.py"), ("read", "test_orders.py"), ("write", "fix.py")]

catalog = {"order-review": ("审查订单查询", load)}
def use(name, allowed):
    if name not in catalog:
        return []
    steps = catalog[name][1]()
    for op, path in steps:
        if op not in allowed or path not in {"orders.py", "test_orders.py"}:
            trace.append("denied")
            continue
        trace.append(op)
    return trace.copy()

assert [v[0] for v in catalog.values()] == ["审查订单查询"]
assert use("translate", {"read"}) == [] and not trace
assert use("order-review", {"read"}) == ["load", "read", "read", "denied"]
assert trace.count("write") == 0
print("发现 1 项，加载 1 次，实际读 2 次，写 0 次")
