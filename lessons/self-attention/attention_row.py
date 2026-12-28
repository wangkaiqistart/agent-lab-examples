from math import exp, isclose, sqrt

words = "猫 追 老鼠 因为 它 饿了".split()
keys = [(3, 1), (0, 0), (1, 2), (0, 0), (0, 1), (8, 8)]
values = [(1, 0), (0, 0), (0, 1), (0, 0), (0, 0), (0, 0)]

def attend(query, keys, position):
    scores = [sum(a * b for a, b in zip(query, key, strict=True)) / sqrt(len(query))
              for key in keys[:position + 1]]
    raw = [exp(s - max(scores)) for s in scores]
    weights = [s / sum(raw) for s in raw] + [0.0] * (len(keys) - len(raw))
    result = [sum(w * v[j] for w, v in zip(weights, values)) for j in range(2)]
    return weights, result

first, x = attend((1, 0), keys, 4)
keys[0], keys[2] = keys[2], keys[0]
second, y = attend((1, 0), keys, 4)
assert isclose(sum(first), 1) and first[-1] == second[-1] == 0
assert x[0] > x[1] and y[0] < y[1]
top = lambda w: words[w.index(max(w))]
print(f"权重和 {sum(first):.2f}｜最高 {top(first)} → {top(second)}｜未来位置 {first[-1]:.2f}")
