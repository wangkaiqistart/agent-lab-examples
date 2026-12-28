import json

def restore(log):
    state = {"version": 1, "passed": None, "note": ""}
    for line in log.splitlines():
        event = json.loads(line)
        match event:
            case {"kind": "note", "text": text}:
                state["note"] = text
            case {"kind": "write", "ok": True, "version": version}:
                if type(version) is int and version > state["version"]:
                    state.update(version=version, passed=None, note="")
            case {"kind": "test", "version": version, "passed": result}:
                if type(version) is int and version == state["version"]:
                    state["passed"] = result if type(result) is bool else None
    state["next"] = next_step(state)
    return state

def next_step(state):
    if state["passed"] is True:
        return "可以交付"
    if state["passed"] is False:
        return "准备修改" if state["note"] else "定位失败"
    return "重新测试"

events = [
    dict(kind="test", version=1, passed=False),
    dict(kind="note", text="拟把 <= 改为 <"),
    dict(kind="write", ok=True, version=2),
    dict(kind="test", version=1, passed=True),
    dict(kind="test", version=2, passed=True),
]
def at(n):
    return restore("\n".join(json.dumps(e) for e in events[:n]))

assert at(2)["passed"] is False and at(2)["version"] == 1
assert at(4)["passed"] is None and at(4)["version"] == 2
assert at(5)["passed"] is True
assert not at(4)["note"]
assert restore(json.dumps(dict(kind="test", version=1, passed="false")))["next"] == "重新测试"
failed = events[:2] + [dict(kind="write", version=2, ok=False)]
assert restore("\n".join(map(json.dumps, failed)))["next"] == "准备修改"
steps = [at(n)["next"] for n in (2, 4, 5)]
assert steps == ["准备修改", "重新测试", "可以交付"]
print(" → ".join(steps))
