"""样本契约规定 reasoning 是 total 的子集，steps 如存在则为完整明细。"""


def summarize(limit, total, *, steps=None, reasoning=None):
    """推理明细已经包含在总输出中。
    只有完整的步骤明细才能和整轮总数对账。"""
    values = [limit] + [n for n in (total, reasoning) if n is not None]
    if steps is not None:
        # 明细可能是一次性迭代器。校验、求和、逐步比较必须针对同一份数据。
        steps = tuple(steps)
        values.extend(steps)
    if any(type(n) is not int or n < 0 for n in values) or not limit:
        raise ValueError("计数无效")
    if total is not None:
        if reasoning is not None and reasoning > total:
            raise ValueError("推理明细超过总数")
        if steps is not None and sum(steps) != total:
            raise ValueError("明细之和不符")
    # 总量缺失时，本例要求取得最终回执才能结算，不自行补零。
    return {
        "total": total,
        "above_request_value": None if total is None else total > limit,
        "step_exceeded": None if steps is None else any(n > limit for n in steps),
    }


def allow(budget, receipts, next_cap):
    """总量未知时暂停。
    只有下一步也能实施明确的总额上限，才可在余额内继续。"""
    if any(type(n) is not int or n < 0 for n in (budget, next_cap)) or next_cap == 0:
        return False
    remaining = budget
    for row in receipts:
        # 边读边扣，只遍历一次。缺失、负值和布尔值都不能当作可结算用量。
        total = row.get("total") if isinstance(row, dict) else None
        if type(total) is not int or total < 0:
            return False
        remaining -= total
    return next_cap <= remaining


if __name__ == "__main__":
    row = summarize(1000, 1500, steps=[700, 800], reasoning=500)
    print(row)
    print(summarize(1000, None))
    print("剩余 900，申请 900 或 901", allow(2400, [row], 900), allow(2400, [row], 901))
