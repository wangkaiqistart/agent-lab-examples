"""一次运行可被复现，也可能复现了同一个错误。模型回答由 Decision 预设。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    minutes: int
    cite: int


@dataclass(frozen=True)
class Run:
    key: str
    release: str
    department: str
    mode: str
    evidence: tuple
    answer: Decision


class Platform:
    def __init__(self):
        self.searches = 0
        self.policy = {"dev": 30, "ops": 10}

    def execute(self, key, release, department, remaining, answer, *, vector=True):
        """预算未知或用尽都不放行。
        通过后只检索本部门与共享信息，记录实际检索模式。"""
        if not all(isinstance(v, str) and v.strip() for v in (key, release)):
            raise ValueError("INVALID_RUN_OR_RELEASE")
        if not isinstance(department, str) or department not in self.policy:
            raise PermissionError("UNKNOWN_DEPARTMENT")
        # 演练每次占用一个单位，调用方传入当前余额。真实系统要原子地预占、结算。
        if type(remaining) is not int or remaining < 1:
            raise ValueError("BUDGET_EXCEEDED")
        self.searches += 1
        rows = ((department + ".md", self.policy[department]), ("help.md", None))
        return Run(key, release, department, "hybrid" if vector else "bm25", rows, answer)

    def replay(self, original, release, department, remaining, *, vector=True):
        """回放先比对身份和版本，直接复用原决策。
        复现文本和来源只能说明行为一致。"""
        if not isinstance(original, Run) or not all(
            isinstance(v, str) and v.strip() for v in (original.key, original.release, release)
        ):
            raise ValueError("INVALID_RUN_OR_RELEASE")
        if original.department != department:
            raise PermissionError("SCOPE_MISMATCH")
        if original.release != release:
            raise ValueError("REPLAY_VERSION_MISMATCH")
        new = self.execute(
            original.key, release, department, remaining, original.answer, vector=vector
        )
        return "match" if new == original else "drift"


def grounded(run):
    """核对结构化断言，避免从任意自然语言中猜测引用所支持的对象。"""
    i = run.answer.cite
    if type(i) is not int or not 1 <= i <= len(run.evidence):
        return "invalid_citation"
    if type(run.answer.minutes) is not int or run.answer.minutes != run.evidence[i - 1][1]:
        return "unsupported"
    return "supported"


if __name__ == "__main__":
    platform = Platform()
    for dept in ("dev", "ops"):
        for index in (3, 1):
            row = platform.execute(f"{dept}-{index}", "A", dept, 1, Decision(30, index))
            print(dept, index, platform.replay(row, "A", dept, 1), grounded(row))
