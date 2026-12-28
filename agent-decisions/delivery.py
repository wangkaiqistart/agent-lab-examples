"""把可安全重试的超时与从未记录的未知状态区分开。"""


def decide(states, remaining):
    """仅当未核验项都明确超时且还有预算才重试，其他情况保留草稿。"""
    missing = [k for k in ("A", "B", "C") if states.get(k) != "verified"]
    if not missing:
        return "publishable"
    can_retry = (
        type(remaining) is int
        and remaining > 0
        and all(states.get(k) == "timeout" for k in missing)
    )
    return ("retry" if can_retry else "draft", missing)


states = {"A": "verified", "B": "verified", "C": "timeout"}
assert decide(states, 1) == ("retry", ["C"])
assert decide(states, 0) == ("draft", ["C"])
del states["C"]
assert decide(states, 1) == ("draft", ["C"])
