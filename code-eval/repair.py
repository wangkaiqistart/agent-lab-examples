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
        if type(budget) is not int or budget < 1:
            raise ValueError("无初始预算")
        self.source.write_text(OLD)
        self.check.write_text(CHECK)
        bad = self.run_checks()
        if bad != [20]:
            raise RuntimeError("没有复现预期边界")
        state = {
            "version": 1,
            "phase": "waiting",
            "left": budget - 1,
            "base": digest(OLD),
            "target": digest(NEW),
            "changes": 0,
            "history": [],
        }
        self.save(state, "failed_baseline", failed=bad)
        return state["target"]

    def resume(self, approved=None, cut=False):
        state = self.load()
        if (state["version"], state["base"], state["target"]) != (
            1,
            digest(OLD),
            digest(NEW),
        ) or state["phase"] not in {"waiting", "applying", "verified", "done"}:
            return "bad_checkpoint"
        actual = self.source.read_text()
        if self.check.read_text() != CHECK or actual not in (OLD, NEW):
            return "review"
        if state["phase"] == "done":
            return (
                "already_done"
                if actual == NEW
                and self.report.exists()
                and digest(self.report.read_text()) == state["report"]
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
            if self.report.read_text() != body:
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
