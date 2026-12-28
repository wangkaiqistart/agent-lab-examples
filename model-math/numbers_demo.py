"""一个标量、八位专家和一张金额单。每个量只回答一个问题。"""

from math import isclose, isfinite


def weighted(weights, values):
    """先核对权重之和及向量长度，再计算一个维度的加权和。
    权重本身不是结论正确的概率。"""
    weights = tuple(weights)
    if any(type(w) not in (int, float) or not isfinite(w) or w < 0 for w in weights):
        raise ValueError("权重无效")
    if not isclose(sum(weights), 1):
        raise ValueError("权重无效")
    return sum(w * x for w, x in zip(weights, values, strict=True))


def activated(routes):
    """共享部分只计一次。
    不同 Token 访问不同的专家，整批涉及的参数会增加。"""
    used = set()
    for pair in routes:
        if (
            len(pair) != 2
            or any(type(n) is not int or not 1 <= n <= 8 for n in pair)
            or pair[0] == pair[1]
        ):
            raise ValueError("每次必须选两位不同的专家")
        used.update(pair)
    if not used:
        raise ValueError("需要至少一枚 Token")
    # 共享参数始终参与，只按访问过的专家去重计算一批涉及的总量。
    return 20 + len(used) * 10


def reward(row, expected):
    """对照宽松的格式奖励与带事实检查的奖励。这里只评分，不更新权重。"""
    valid = type(row.get("amount")) is int
    return int(valid), int(valid and row["amount"] == expected)


if __name__ == "__main__":
    print("注意力", weighted([0.2, 0.8], [10, 30]))
    print("单次与整批", activated([(1, 3)]), activated([(1, 3), (2, 5)]))
    print("格式分和事实分", reward({"amount": 80}, 18))
