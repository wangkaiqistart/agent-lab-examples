from unittest import TestCase

test = TestCase()

def plan(*, route=False, tool=False, delegates=0, persistent=False, replan=False,
         write=False, approved=False):
    # delegates 是独立子助手数，主助手只负责组织。单个执行者按工具层处理。
    if type(delegates) is not int or delegates < 0:
        raise ValueError("助手数必须是非负整数")
    level = 1
    if any(type(flag) is not bool for flag in (route, tool, persistent, replan, write)):
        raise ValueError("能力开关必须是布尔值")
    if route:
        level = 2
    if tool or write or delegates or persistent or replan:
        level = 3
    if delegates >= 2:
        level = 4
    if persistent is True and replan is True:
        level = 5
    action = "等待审批" if write and approved is not True else "进入执行检查"
    return level, action

test.assertEqual(plan()[0], 1)
test.assertEqual(plan(route=True)[0], 2)
test.assertEqual(plan(tool=True)[0], 3)
test.assertEqual(plan(delegates=2)[0], 4)
test.assertEqual(plan(persistent=True)[0], 3)  # 按固定间隔轮询工具
test.assertEqual(plan(persistent=True, delegates=2)[0], 4)
test.assertEqual(plan(delegates=2, persistent=True, replan=True)[0], 5)
test.assertTrue(plan(delegates=1)[0] == plan(replan=True)[0] == 3)
for options in ({"delegates": True}, {"delegates": -1}, {"persistent": "false"}):
    try:
        plan(**options)
    except ValueError:
        continue
    raise AssertionError("不能接受含糊的级别参数")
test.assertEqual(plan(persistent=True, replan=True, write=True), (5, "等待审批"))
for answer in ["false", "rejected", 1, None]:
    test.assertEqual(plan(write=True, approved=answer), (3, "等待审批"))
test.assertEqual(plan(write=True, approved=True), (3, "进入执行检查"))
print("调用工具 L3｜多助手 L4｜持续任务 L5 仍需审批")
