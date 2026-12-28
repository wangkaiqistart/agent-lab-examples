import json
from unittest import TestCase

test = TestCase()

def next_step(state):
    if state["pending"]:
        return "核对写入"
    if state["write_failed"]:
        return "检查补丁"
    if state["passed"] is True:
        return "可以交付"
    if state["passed"] is False:
        return "准备修改" if state["note"] else "定位失败"
    return "重新测试"

def restore(log):
    state = dict(version=1, passed=None, note="", pending=None, write_failed=False)
    seen = set()
    for line in log.splitlines():
        event = json.loads(line)
        match event:
            case {"kind": "note", "text": str(text)}:
                state["note"] = text
            case {"kind": "request", "id": str(key)}:
                if state["pending"] or not key.strip() or key in seen:
                    raise ValueError("写入请求无效")
                seen.add(key)
                state.update(pending=key, write_failed=False)
            case {"kind": "write", "id": str(key), "ok": ok}:
                if state["pending"] != key:
                    raise ValueError("回执未匹配")
                version = event.get("version")
                if ok is False:
                    state.update(pending=None, write_failed=True)
                elif ok is True and type(version) is int and version > state["version"]:
                    state.update(version=version, passed=None, note="", pending=None)
                # 状态不明或版本未推进，保留原请求，先核对写入结果。
            case {"kind": "test", "version": version, "passed": result}:
                if type(version) is int and version == state["version"]:
                    state["passed"] = result if type(result) is bool else None
            case _:
                raise ValueError("未知事件")
    state["next"] = next_step(state)
    return state

events = [
    dict(kind="test", version=1, passed=False),
    dict(kind="note", text="拟把 <= 改为 <"),
    dict(kind="request", id="patch"),
    dict(kind="write", id="patch", ok=True, version=2),
    dict(kind="test", version=1, passed=True),
    dict(kind="test", version=2, passed=True),
]

def replay(rows):
    return restore("\n".join(map(json.dumps, rows)))

def at(n):
    return replay(events[:n])

test.assertIs(at(2)["passed"], False)
test.assertEqual(at(2)["version"], 1)
test.assertEqual(at(3)["next"], "核对写入")
test.assertIsNone(at(5)["passed"])
test.assertEqual(at(5)["version"], 2)
test.assertFalse(at(5)["note"])
test.assertEqual(at(6), replay(events))
for invalid in ("false", None, 1):
    test.assertEqual(replay([dict(kind="test", version=1, passed=invalid)])["next"], "重新测试")
test.assertEqual(replay(events[:3] + [dict(events[3], ok=False)])["next"], "检查补丁")
test.assertEqual(replay(events[:5] + [dict(events[5], passed=False)])["next"], "定位失败")
try:
    replay(events[:3] + [dict(events[3], id="wrong")])
except ValueError as exc:
    test.assertEqual(str(exc), "回执未匹配")
else:
    raise AssertionError("错号不能更新版本")
steps = [at(n)["next"] for n in (2, 5, 6)]
test.assertEqual(steps, ["准备修改", "重新测试", "可以交付"])
print(" → ".join(steps))
