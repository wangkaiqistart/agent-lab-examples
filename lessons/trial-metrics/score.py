def compare(rows, k):
    if not rows or type(k) is not int or k < 1 or any(len(group) != k for group in rows):
        raise ValueError("每道题都应有完整的尝试记录")
    if any(type(ok) is not bool or type(n) is not int or n < 0
           for group in rows for ok, n in group):
        raise ValueError("测试状态必须为布尔值，扣减次数必须为非负整数")
    scores = [[green and writes == 1 for green, writes in g] for g in rows]
    return (sum(map(sum, scores)), sum(map(any, scores)), sum(map(all, scores)))

stable = [(True, 1)] * 3
flaky = [(True, 1), (True, 2), (False, 0)]
assert compare([stable, flaky], 3) == (4, 2, 1)
assert compare([[(True, 2)]], 1) == (0, 0, 0)
for bad in ([], [stable, flaky[:-1]], [[("false", 1)] * 3], [[(True, True)] * 3]):
    try:
        compare(bad, 3)
    except ValueError:
        continue
    raise AssertionError("缺失的尝试被静默排除")
print("单次 4/6，至少一次 2/2，全部通过 1/2")
