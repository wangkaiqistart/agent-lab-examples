"""用一个注意力头演示缩放点积、因果遮罩和温度采样。"""

from math import exp, isfinite, sqrt


def probabilities(scores, temperature=1.0):
    if not scores or not isfinite(temperature) or temperature <= 0:
        raise ValueError("需要非空分数和正温度")
    if not all(isfinite(score) for score in scores):
        raise ValueError("分数需要是有限数值")
    peak = max(scores)
    weights = [exp((s - peak) / temperature) for s in scores]
    total = sum(weights)
    return [w / total for w in weights]


def attend(query, keys, values, position):
    """给定第 position 个位置的查询，只能使用当前位置及以前的键和值。"""
    if not query or len(keys) != len(values) or not 0 <= position < len(keys):
        raise ValueError("键、值或位置无效")
    if any(len(key) != len(query) for key in keys):
        raise ValueError("维度不匹配")
    if not values[0] or any(len(value) != len(values[0]) for value in values):
        raise ValueError("值向量长度必须相同且非空")
    visible = slice(0, position + 1)
    scores = [
        sum(a * b for a, b in zip(query, key, strict=True)) / sqrt(len(query))
        for key in keys[visible]
    ]
    weights = probabilities(scores)
    context = [
        sum(w * v for w, v in zip(weights, column, strict=True))
        for column in zip(*values[visible], strict=True)
    ]
    return weights, context


def nucleus(logits, temperature, top_p):
    """先按温度得到分布，再按累计概率筛选，最后归一化。"""
    if not 0 < top_p <= 1:
        raise ValueError("累计概率范围无效")
    ps = probabilities(logits, temperature)
    kept = {}
    total = 0
    for idx in sorted(range(len(ps)), key=lambda i: -ps[i]):
        kept[idx] = ps[idx]
        total += ps[idx]
        if total >= top_p:
            break
    return {idx: prob / total for idx, prob in kept.items()}


if __name__ == "__main__":
    keys = [[1, 0], [0, 1], [20, 20]]
    values = [[10], [30], [900]]
    print("等权读取", attend([1, 1], keys, values, 1))
    print("候选下标", list(nucleus([3, 2, 1], 1, 0.8)))
