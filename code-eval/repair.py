"""会话到期修复。仅在本程序创建的临时练习目录使用，单进程、单写者。"""

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

OLD = "def active(now, start, end):\n    return start <= now <= end\n"
NEW = OLD.replace("now <=", "now <")
CHECK = """from session import active
import json
cases=[(9,False),(10,True),(19,True),(20,False),(21,False)]
bad=[n for n,want in cases if active(n,10,20)!=want]
print(json.dumps(bad))
raise SystemExit(1 if bad else 0)
"""


def digest(text):
    return sha256(text.encode()).hexdigest()


def valid_checkpoint(state):
    """只验证本练习能产生的状态。预算和动作次数必须对得上，坏档不能当成待审批。"""
    if not isinstance(state, dict):
        return False
    for key in ("version", "left", "budget", "changes"):
        n = state.get(key)
        if type(n) is not int or not 0 <= n < 2**53:
            return False
    if (
        state["version"] != 1
        or state.get("base") != digest(OLD)
        or state.get("target") != digest(NEW)
    ):
        return False

    phase = state.get("phase")
    log = state.get("history")
    if phase not in ("waiting", "applying", "verified", "done"):
        return False
    if not isinstance(log, list) or not log or not all(isinstance(row, dict) for row in log):
        return False
    if log[0] != {"event": "failed_baseline", "failed": [20]}:
        return False
    # 复现、写入和每次回归各用一份预算。生成报告不额外消耗。
    spent = len(log) - int(phase == "done")
    if state["left"] + spent != state["budget"]:
        return False
    if state["changes"] != int(phase in ("verified", "done")):
        return False
    if phase == "waiting":
        return len(log) == 1 and "approval" not in state and "report" not in state
    if state.get("approval") != digest(NEW) or log[1:2] != [{"event": "intent"}]:
        return False

    tail = log[2:]
    if phase == "done":
        if not isinstance(state.get("report"), str) or tail[-1:] != [{"event": "delivered"}]:
            return False
        tail = tail[:-1]
    elif "report" in state:
        return False
    if phase in ("verified", "done"):
        if tail[-1:] != [{"event": "regression", "failed": [], "tested": digest(NEW)}]:
            return False
        tail = tail[:-1]
    return all(
        row.get("event") == "verify_failed"
        and isinstance(row.get("failed"), list)
        and bool(row["failed"])
        and all(type(n) is int for n in row["failed"])
        for row in tail
    )


class Repair:
    def __init__(self, root):
        self.root = Path(root)
        self.source = self.root / "session.py"
        self.check = self.root / "check.py"
        self.point = self.root / "checkpoint.json"
        self.report = self.root / "login-fix.md"

    def save(self, state, event, **fields):
        state["history"].append({"event": event, **fields})
        tmp = self.point.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.point)

    def load(self):
        return json.loads(self.point.read_text(encoding="utf-8"))

    def run_checks(self):
        # 只执行由程序创建且内容完全匹配的练习文件。
        if self.check.read_text() != CHECK or self.source.read_text() not in (OLD, NEW):
            raise ValueError("练习文件与基线不一致")
        result = subprocess.run(
            [sys.executable, "-B", "-S", "check.py"],
            cwd=self.root,
            timeout=5,
            capture_output=True,
            text=True,
            env={"PYTHONUTF8": "1"},
        )
        failures = json.loads(result.stdout)
        if result.returncode != int(bool(failures)):
            raise RuntimeError("测试进程与报告不一致")
        return failures

    def start(self, budget=3):
        if self.point.exists() or self.source.exists() or self.check.exists():
            raise FileExistsError("练习工作区必须为空")
        if type(budget) is not int or not 1 <= budget < 2**53:
            raise ValueError("无初始预算")
        self.source.write_text(OLD)
        self.check.write_text(CHECK)
        bad = self.run_checks()
        if bad != [20]:
            raise RuntimeError("没有复现预期边界")
        state = {
            "version": 1,
            "phase": "waiting",
            "budget": budget,
            "left": budget - 1,
            "base": digest(OLD),
            "target": digest(NEW),
            "changes": 0,
            "history": [],
        }
        self.save(state, "failed_baseline", failed=bad)
        return state["target"]

    def resume(self, approved=None, cut=False):
        try:
            state = self.load()
        except (OSError, ValueError, RecursionError):
            return "bad_checkpoint"
        if not valid_checkpoint(state):
            return "bad_checkpoint"
        try:
            actual = self.source.read_text()
            checks = self.check.read_text()
        except (OSError, UnicodeError):
            return "review"
        if checks != CHECK or actual not in (OLD, NEW):
            return "review"
        if state["phase"] == "done":
            return (
                "already_done"
                if actual == NEW
                and self.report.is_file()
                and sha256(self.report.read_bytes()).hexdigest() == state["report"]
                else "review"
            )
        if state["phase"] == "waiting":
            if actual != OLD:
                return "review"
            if approved != state["target"]:
                return "waiting"
            if state["left"] < 1:
                return "exhausted"
            state.update(phase="applying", left=state["left"] - 1, approval=approved)
            self.save(state, "intent")
            self.source.write_text(NEW)
            if cut:
                return "interrupted"
        # 写入意图已有记录，但断点可能位于写入之前或之后。查实际文件，不能直接重发。
        if self.source.read_text() != NEW or state.get("approval") != digest(NEW):
            return "review"
        if state["phase"] == "applying":
            if state["left"] < 1:
                return "exhausted"
            state["left"] -= 1
            bad = self.run_checks()
            if bad:
                self.save(state, "verify_failed", failed=bad)
                return "failed"
            state.update(phase="verified", changes=1)
            self.save(state, "regression", failed=[], tested=digest(NEW))
        if state["history"][-1].get("tested") != digest(NEW):
            return "review"
        body = (
            "# 会话修复\n\n到期点 20 被误判为有效。将上界改为严格小于。\n\n原有 5 个用例均通过，版本 "
            + digest(NEW)
            + "。\n"
        )
        if self.report.exists():
            if not self.report.is_file() or self.report.read_bytes() != body.encode():
                return "review"
        else:
            self.report.write_text(body)
        state.update(phase="done", report=digest(body))
        self.save(state, "delivered")
        return "done"


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        task = Repair(tmp)
        patch = task.start()
        print("审批前", task.resume())
        print("写入后", task.resume(patch, cut=True))
        print("恢复", Repair(tmp).resume())
        print("再恢复", Repair(tmp).resume())
        print([item["event"] for item in task.load()["history"]])
