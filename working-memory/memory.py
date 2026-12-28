"""单任务、单写者的事件日志。演示用文件不提供事务或跨进程锁。"""

import json
import tempfile
from pathlib import Path


def record(path, **event):
    """意图、回执和测试结果分别写入。
    落盘的事件可供另一次读取恢复状态。"""
    with path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(event, ensure_ascii=False) + "\n")


def restore(path):
    """建议只会改变便签。
    结果必须匹配当前版本的请求。
    写入后清空旧结论，先等待复测。"""
    state = {"version": "v1", "note": "", "fact": None, "pending": None}
    seen = set()
    with path.open(encoding="utf-8") as log:
        for line in log:
            event = json.loads(line)
            kind = event["kind"]
            if kind == "proposal":
                # 模型说会修正，便签可以变，事实与版本不能跟着变。
                state["note"] = event["text"]
                continue
            key = event.get("id")
            if not isinstance(key, str) or not key.strip():
                raise ValueError("缺少调用编号")
            if event.get("version") != state["version"]:
                raise ValueError("旧版本事件")
            if kind in ("test", "write"):
                if state["pending"] or key in seen:
                    raise ValueError("有未决调用或编号重复")
                state["pending"] = (kind, key)
                seen.add(key)
            elif kind == "result" and state["pending"] == ("test", key):
                # 这道到期判断题只有布尔答案。缺失值和整数不能充当判断结果。
                if any(type(event.get(k)) is not bool for k in ("ok", "expected", "actual")):
                    raise ValueError("需要明确的布尔观测")
                state["fact"] = {
                    "source": key,
                    "version": state["version"],
                    "tool_ok": event["ok"],
                    "expected": event["expected"],
                    "actual": event["actual"],
                    "assertion_passed": event["ok"] is True
                    and event["expected"] is event["actual"],
                }
                state["pending"] = None
            elif kind == "receipt" and state["pending"] == ("write", key):
                # 示例只接受已核验过的成功回执。失败或未知应由宿主另行核查。
                if (
                    event.get("confirmed") is not True
                    or not isinstance(event.get("new_version"), str)
                    or not event["new_version"].strip()
                    or event["new_version"] == state["version"]
                ):
                    raise ValueError("尚未确认新版本")
                state.update(version=event["new_version"], fact=None, pending=None, note="")
            else:
                raise ValueError("没有对应的请求")
    return state


def fixture(path):
    """用恰好到期的时刻计算返回值，工具执行完毕，业务断言却失败。"""
    call = dict(id="test-001", version="v1")
    record(path, kind="test", **call)
    now = expires_at = 100
    record(path, kind="result", ok=True, expected=False, actual=now <= expires_at, **call)
    record(path, kind="proposal", text="把小于等于改成小于")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "events.jsonl"
        fixture(path)
        print(json.dumps(restore(path)["fact"], ensure_ascii=False))
        record(path, kind="write", id="patch", version="v1")
        print("待核对", restore(path)["pending"])
