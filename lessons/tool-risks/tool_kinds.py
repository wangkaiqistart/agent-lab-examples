from unittest import TestCase

test = TestCase()

rules = {"查单": ("感知", "read", False), "修改运单": ("执行", "write", True),
         "请求确认": ("协作", "ask", False)}
calls = []

def invoke(name, permissions, approved=False):
    if not isinstance(name, str) or name not in rules:
        return "未知"
    kind, permission, confirm = rules[name]
    if not isinstance(permissions, (set, frozenset)) or permission not in permissions:
        return "拒绝"
    if confirm and approved is not True:
        return "待确认"
    calls.append((kind, name))
    return "已放行"

test.assertEqual(invoke("查单", set()), "拒绝")
test.assertEqual(invoke("查单", {"read"}), "已放行")
test.assertEqual(invoke("修改运单", {"write"}), "待确认")
for answer in ["false", "rejected", 1, None]:
    test.assertEqual(invoke("修改运单", {"write"}, answer), "待确认")
test.assertEqual(invoke("修改运单", "write", True), "拒绝")
test.assertEqual(invoke("请求确认", {"ask"}), "已放行")
test.assertEqual(invoke("未知动作", {"write"}, True), "未知")
test.assertEqual(calls, [("感知", "查单"), ("协作", "请求确认")])
test.assertEqual(invoke("修改运单", {"write"}, True), "已放行")
test.assertEqual(calls, [("感知", "查单"), ("协作", "请求确认"), ("执行", "修改运单")])
print("查单放行｜改址先等待再放行｜协作已登记｜真实写入 0")
