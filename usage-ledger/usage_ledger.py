"""重试与回执重送。只核对合成的用量报告，金额以微美元为单位。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Receipt:
    """同一个任务 R7 先后发起 A 和 B 两次调用。
    A 超时时尚不知道费用，B 的第二次投递仍然是那次 B。"""

    tenant: str
    run: str
    attempt: str
    micros: int | None


def accept(ledger, receipt):
    """一个尝试只结算一次。每次真正重试都要分配新的 attempt。"""
    key = (receipt.tenant, receipt.run, receipt.attempt)
    if any(not isinstance(value, str) or not value.strip() for value in key):
        raise ValueError("归属和尝试编号不能为空")
    amount = receipt.micros
    if amount is not None and (type(amount) is not int or amount < 0):
        raise ValueError("金额必须为非负整数或未知")

    if key not in ledger:
        ledger[key] = amount
        return "new"
    # 未知金额可以补齐，迟到的空值不能擦掉已确认金额。
    if amount is None or amount == ledger[key]:
        return "ignored"
    if ledger[key] is not None:
        raise ValueError("同一次尝试出现两笔不同金额，需要对账")
    ledger[key] = amount
    return "settled"


def report(ledger, tenant):
    """B 已知 700，A 还没结算，总数保持未知。
    A 的 300 到达后才可报告 1,000 微美元。"""
    rows = {(run, attempt): value for (t, run, attempt), value in ledger.items() if t == tenant}
    known = sum(value for value in rows.values() if value is not None)
    unknown = sum(value is None for value in rows.values())
    return {
        "runs": len({run for run, _ in rows}),
        "attempts": len(rows),
        "known_micros": known,
        "unknown_attempts": unknown,
        "total_micros": None if unknown else known,
    }


def demo():
    ledger = {}
    # A 超时，暂未收到价格。B 是真正的重试，B 的回执又被投递了一次。
    for attempt, cost in [("A", None), ("B", 700), ("B", 700), ("A", 300)]:
        action = accept(ledger, Receipt("alpha", "R7", attempt, cost))
        row = report(ledger, "alpha")
        print(attempt, action, "已知", row["known_micros"], "未知", row["unknown_attempts"])
    print(row["runs"], "个任务", row["attempts"], "次尝试", row["total_micros"], "微美元")


if __name__ == "__main__":
    demo()
