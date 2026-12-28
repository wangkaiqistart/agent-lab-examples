from unittest import TestCase

test = TestCase()

def load(trace):
    trace.append("load")
    return [("read", "orders.py"), ("read", "test_orders.py"), ("write", "fix.py")]

catalog = {"order-review": ("审查订单查询", load)}

def use(name, allowed):
    trace = []
    if name not in catalog:
        return trace
    for op, path in catalog[name][1](trace):
        if op not in allowed or path not in {"orders.py", "test_orders.py"}:
            trace.append(f"denied:{op}")
        else:
            trace.append(op)
    return trace

test.assertEqual([v[0] for v in catalog.values()], ["审查订单查询"])
test.assertEqual(use("translate", {"read"}), [])
first = use("order-review", {"read"})
test.assertEqual(first, ["load", "read", "read", "denied:write"])
test.assertEqual(use("order-review", set()), ["load", "denied:read", "denied:read", "denied:write"])
test.assertEqual(first.count("read"), 2)
print(f"发现 {len(catalog)} 项，加载 {first.count('load')} 次，"
      f"模拟读取 {first.count('read')} 次，写入请求被拒")
