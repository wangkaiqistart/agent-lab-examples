"""四道题的分母分别是任务、选择点、回答和引用。空分母保留未知。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Trial:
    case: str
    passed: bool
    required: str | None
    selected: str | None
    unsupported: bool
    citations: tuple[bool, ...]


CASES = [
    Trial("A", True, "delivery", "delivery", False, (True,)),
    Trial("B", True, None, None, False, ()),
    Trial("C", False, "delivery", "delivery", True, (True, False)),
    Trial("D", False, "delivery", "stock", True, (False,)),
]


def metrics(rows):
    rows = list(rows)
    if len({item.case for item in rows}) != len(rows):
        raise ValueError("同一题不能重复计入本轮")

    def ratio(values):
        flags = list(values)
        if any(type(v) is not bool for v in flags):
            raise ValueError("未打分的记录请先单独处理")
        return (sum(flags), len(flags)) if flags else None

    return {
        "任务": ratio(r.passed for r in rows),
        "选择": ratio(r.required == r.selected for r in rows),
        "有调用的选择": ratio(r.required == r.selected for r in rows if r.selected is not None),
        "无依据": ratio(r.unsupported for r in rows),
        "引用": ratio(flag for r in rows for flag in r.citations),
    }


if __name__ == "__main__":
    print(metrics(CASES))
