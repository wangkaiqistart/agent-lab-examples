from unittest import TestCase

test = TestCase()

def channel(source, target):
    routes = {("ui", "agent"): "AG-UI", ("agent", "ui"): "AG-UI",
              ("agent", "agent"): "A2A", ("agent", "tool"): "MCP"}
    return routes.get((source, target))


def resume(report, task):
    # 按现有任务查状态，不再次发起委托。状态名是本地教学约定。
    if not isinstance(task, dict) or task.get("id") != report["remote"]:
        return "任务不匹配"
    state = task.get("state")
    if state in ("进行中", "待补图", "失败"):
        return state
    # “通过”只由本地验收得出，不能照抄远端状态。
    if state != "completed":
        return "待复核"
    covered = task.get("covered")
    if not isinstance(covered, list) or not covered:
        return "待复核"
    if any(not isinstance(key, str) or not key.strip() for key in covered):
        return "待复核"
    if len(covered) != len(set(covered)) or set(covered) != report["devices"]:
        return "待复核"
    return "通过"

steps = [("ui", "agent"), ("agent", "agent"), ("agent", "tool"), ("agent", "ui")]
report = dict(id="R8", run="U3", call="C2", remote="T9", devices={"A", "B"})
records = [dict(report=report["id"], step=i, protocol=channel(a, b))
           for i, (a, b) in enumerate(steps, 1)]
test.assertIsNone(channel("ui", "tool"))
test.assertEqual({r["report"] for r in records}, {"R8"})
test.assertEqual(len(set(r["protocol"] for r in records)), 3)
remote = {"id": "T9", "state": "completed", "covered": ["A"]}
test.assertEqual(resume(report, dict(remote, id="T8")), "任务不匹配")
test.assertEqual(resume(report, {"id": "T9", "state": "待补图"}), "待补图")
test.assertEqual(resume(report, remote), "待复核")
test.assertEqual(resume(report, dict(remote, covered=["A", "B"])), "通过")
test.assertEqual(resume(report, dict(remote, covered=["B", "A"])), "通过")
for state in ("通过", "received", None, []):
    test.assertEqual(resume(report, dict(remote, state=state, covered=["A", "B"])), "待复核")
for bad in ("AB", {"A": False, "B": False}, None, [], ["A", ""], ["A", []], ["A", "B", "A"]):
    test.assertEqual(resume(report, dict(remote, covered=bad)), "待复核")
print(" → ".join(r["protocol"] for r in records) + "｜T9 补齐两台设备后通过")
