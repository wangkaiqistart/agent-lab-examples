"""合并来自同一版本的只读审查。模型提交观察，执行状态由程序另行提供。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    task: str
    revision: str
    issue: str
    claim: str
    source: str
    quote: str


# 调度方指定每个任务检查的问题，两个任务独立核对同一条规则。
ASSIGNMENTS = {
    "owner": "用户隔离",
    "second": "用户隔离",
    "lines": "明细完整",
    "perf": "查询次数",
}


def inspect_report(row, revision, sources):
    """按版本、约定问题和授权文件集合核对摘录。
    字面匹配仅说明内容存在，不能证明测试检查了订单属主。"""
    if row.revision != revision or row.issue != ASSIGNMENTS[row.task]:
        return "wrong_scope"
    if any(not isinstance(text, str) or not text.strip() for text in (row.claim, row.quote)):
        return "missing_text"
    # 只用分派时给出的材料查证，不把返回的文件名当成本地路径打开。
    if row.source not in sources or row.quote not in sources[row.source]:
        return "no_evidence"
    return "literal_match"


def merge(reports, outcomes, revision, sources):
    """先核对任务身份和执行结果，再按问题与主张归组。
    争议、超时和拒收独立列出，有一项未解就返回 hold。"""
    received = {}
    for row in reports:
        if row.task not in ASSIGNMENTS or row.task in received:
            raise ValueError("任务未分派或重复提交")
        received[row.task] = row

    issues, blocked, rejected = {}, {}, {}
    for task, issue in ASSIGNMENTS.items():
        if outcomes.get(task) != "finished":
            blocked[task] = outcomes.get(task, "no_event")
        elif task not in received:
            blocked[task] = "missing_report"
        else:
            row = received[task]
            reason = inspect_report(row, revision, sources)
            if reason != "literal_match":
                rejected[task] = reason
                continue
            claims = issues.setdefault(issue, {})
            claims.setdefault(row.claim, []).append(task)

    # 不用到达顺序裁决不同意见。相同说法保留各自的任务编号。
    agreed = {k: v for k, v in issues.items() if len(v) == 1}
    conflicts = {k: v for k, v in issues.items() if len(v) > 1}
    return {
        "status": "hold" if conflicts or blocked or rejected else "ready_for_review",
        "uncontested": agreed,
        "conflicts": conflicts,
        "blocked": blocked,
        "rejected": rejected,
    }


def sample():
    """两人引用相同的 assert orders，分别说用户隔离已覆盖和未覆盖。
    明细检查引用了一行不存在的断言，性能任务超时。"""
    sources = {"orders.py": "return all_orders", "tests.py": "assert orders"}
    reports = [
        Observation("owner", "r7", "用户隔离", "未覆盖", "tests.py", "assert orders"),
        Observation("second", "r7", "用户隔离", "已覆盖", "tests.py", "assert orders"),
        Observation("lines", "r7", "明细完整", "已覆盖", "tests.py", "assert lines"),
    ]
    outcomes = {
        "owner": "finished",
        "second": "finished",
        "lines": "finished",
        "perf": "timeout",
    }
    return reports, outcomes, "r7", sources


if __name__ == "__main__":
    report = merge(*sample())
    print("整体", report["status"])
    print("冲突", *report["conflicts"])
    print("未完成", report["blocked"])
    print("拒收", report["rejected"])
