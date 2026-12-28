def gate(version, history, *, unsettled=False):
    if unsettled:
        return "核对现场"
    latest = {name: status for rev, name, status in history if rev == version}
    missing = [name for name in ("边界", "回归") if latest.get(name) != "通过"]
    return "重测" + "、".join(missing) if missing else "可交付"

events = [("r1", "边界", "通过"), ("r1", "回归", "通过")]
assert gate("r2", events) == "重测边界、回归"
events += [("r2", "边界", "通过"), ("r2", "边界", "取消")]
assert gate("r2", events) == "重测边界、回归"
events.append(("r2", "边界", "通过"))
assert gate("r2", events) == "重测回归"
events.append(("r2", "回归", "通过"))
assert gate("r2", events, unsettled=True) == "核对现场"
assert gate("r2", events) == "可交付"
print("旧结果不沿用｜取消后需重测｜补齐两项才交付")
