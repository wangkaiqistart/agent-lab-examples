from unittest import TestCase

test = TestCase()

def gate(version, history, *, unsettled=False):
    if unsettled or not isinstance(version, str) or not version.strip():
        return "核对现场"
    latest = {name: status for rev, name, status in history if rev == version}
    missing = [name for name in ("目标", "边界", "回归") if latest.get(name) != "通过"]
    return "重测" + "、".join(missing) if missing else "可交付"

events = [("r1", name, "通过") for name in ("目标", "边界", "回归")]
test.assertEqual(gate("r2", events), "重测目标、边界、回归")
events.append(("r2", "目标", "通过"))
events += [("r2", "边界", "通过"), ("r2", "边界", "取消")]
test.assertEqual(gate("r2", events), "重测边界、回归")
events.append(("r2", "边界", "通过"))
test.assertEqual(gate("r2", events), "重测回归")
events.append(("r2", "回归", "通过"))
events.append(("r2", "目标", "失败"))
test.assertEqual(gate("r2", events), "重测目标")
events.append(("r2", "目标", "通过"))
test.assertEqual(gate("r2", events, unsettled=True), "核对现场")
test.assertEqual(gate("r2", events), "可交付")
for bad in (None, "", " ", 2):
    checks = [(bad, name, "通过") for name in ("目标", "边界", "回归")]
    test.assertEqual(gate(bad, checks), "核对现场")
print("旧结果不沿用｜取消后需重测｜三项通过才交付")
