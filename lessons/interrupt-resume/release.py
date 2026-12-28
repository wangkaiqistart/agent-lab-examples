import json
from unittest import TestCase

test = TestCase()

def start(checks):
    required = {"build", "unit", "integration", "scan"}
    if not isinstance(checks, dict) or set(checks) != required:
        return None
    if not all(v is True for v in checks.values()):
        return None
    return json.dumps({"ticket": "R7", "path": ["等待"], "left": 1})

def resume(saved, ticket, decision, smoke):
    state = json.loads(saved)
    # 恢复校验是业务逻辑，不能依赖可被 python -O 关闭的断言。
    if not isinstance(state, dict) or state.get("path") != ["等待"]:
        raise ValueError("等待状态不符")
    if not isinstance(ticket, str) or not ticket.strip() or state.get("ticket") != ticket:
        raise ValueError("工单或暂停点不匹配")
    if type(state.get("left")) is not int or state["left"] != 1:
        raise ValueError("剩余预算不符")
    if not isinstance(smoke, list) or any(type(value) is not bool for value in smoke):
        raise ValueError("灰度结果必须是布尔值列表")
    if decision not in ("approve", "reject"):
        raise ValueError("非法审批决定")
    path = state["path"]
    if decision == "reject":
        return path + ["拒绝"]
    path.extend(["批准", "灰度"])
    for ok in smoke:
        if ok:
            return path + ["完成"]
        if not state["left"]:
            return path + ["回滚"]
        state["left"] -= 1
        path.append("重试")
    return path + ["待验证"]

test.assertIsNone(start({"build": True}))
test.assertIsNone(start(dict(build=True, unit=True, integration=1, scan=True)))
saved = start(dict(build=True, unit=True, integration=True, scan=True))
for ticket, values in [("other", [True]), ("R7", ["false"]), ("R7", [1]), ("R7", [True, "false"])]:
    try:
        resume(saved, ticket, "approve", values)
    except ValueError:
        continue
    raise AssertionError("不应放行")
test.assertEqual(resume(saved, "R7", "approve", [])[-1], "待验证")
test.assertEqual(resume(saved, "R7", "reject", []), ["等待", "拒绝"])
test.assertEqual(resume(saved, "R7", "approve", [False, False])[-1], "回滚")
path = resume(saved, "R7", "approve", [False, True])
test.assertEqual(path, ["等待", "批准", "灰度", "重试", "完成"])
print(" → ".join(path))
