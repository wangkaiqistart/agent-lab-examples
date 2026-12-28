"""装配器只接受完成的工具交换。样本里的 cost 是预先估计的预算单位。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Block:
    key: str
    text: str
    cost: int
    required: bool = False
    priority: int = 0
    call: str | None = None
    result: str | None = None


def compact_test_result(source, version, rows):
    """这道到期判断只有布尔答案。缺失值或整数不能充当通过的证据。"""
    rows = list(rows)
    mismatches = []
    for name, arg, expected, actual in rows:
        if type(expected) is not bool or type(actual) is not bool:
            raise ValueError("需要布尔断言")
        if expected is not actual:
            mismatches.append((name, arg, expected, actual))
    return f"{source} {version} {len(mismatches)}/{len(rows)} 项失败 {mismatches}"


def validate_pair(block):
    """一个块可以同时携带请求和结果。
    缺少结果、编号不匹配都不能组装为一次完成的调用。"""
    if block.call is None and block.result is None:
        return
    if not isinstance(block.call, str) or not block.call.strip() or block.call != block.result:
        raise ValueError("MISSING_TOOL_RESULT")


def pack(blocks, budget):
    """先做数据完整性校验，丢掉坏数据会掩盖上一轮未结束的工具操作。"""
    if type(budget) is not int or budget < 0:
        raise ValueError("预算无效")
    blocks = list(blocks)
    if len({b.key for b in blocks}) != len(blocks):
        raise ValueError("材料编号重复")
    calls = set()
    for b in blocks:
        validate_pair(b)
        if b.call is not None:
            if b.call in calls:
                raise ValueError("调用重复")
            calls.add(b.call)
        if type(b.cost) is not int or b.cost <= 0:
            raise ValueError("成本无效")

    chosen = {b.key for b in blocks if b.required}
    left = budget - sum(b.cost for b in blocks if b.required)
    if left < 0:
        raise ValueError("REQUIRED_TOO_LARGE")
    # 稳定排序保证同等级按输入顺序选择。选取顺序不代表提交顺序。
    for b in sorted(blocks, key=lambda block: -block.priority):
        if b.key not in chosen and b.cost <= left:
            left -= b.cost
            chosen.add(b.key)
    return [b for b in blocks if b.key in chosen]


def sample():
    report = compact_test_result(
        "test-001",
        "v1",
        [("before", 99, True, True), ("equal", 100, False, True), ("after", 101, False, False)],
    )
    return [
        Block("request", "保留原测试", 64, True),
        Block("history", "之前的排查记录", 600, priority=5),
        Block("assertion", report, 130, True, call="test-001", result="test-001"),
    ]


if __name__ == "__main__":
    chosen = pack(sample(), 1000 - 128 - 150)
    print("可用 722，入选", sum(b.cost for b in chosen))
    for item in chosen:
        print(item.key, item.text)
    try:
        pack(sample(), 193)
    except ValueError as error:
        print(error)
