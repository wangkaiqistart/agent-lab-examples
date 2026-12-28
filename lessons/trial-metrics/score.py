from unittest import TestCase

test = TestCase()

def compare(rows, k):
    if not isinstance(rows, (list, tuple)) or not rows or type(k) is not int or k < 1:
        raise ValueError("需要非空题组和正整数 k")
    scores = []
    for group in rows:
        if not isinstance(group, (list, tuple)) or len(group) != k:
            raise ValueError("每道题都要有完整的尝试记录")
        passed = 0
        for pair in group:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("需要测试状态与扣减次数")
            ok, writes = pair
            if type(ok) is not bool or type(writes) is not int or writes < 0:
                raise ValueError("需要布尔状态和非负整数次数")
            passed += int(ok and writes == 1)
        scores.append(passed)
    tasks = len(scores)
    return ((sum(scores), tasks * k),
            (sum(n > 0 for n in scores), tasks),
            (scores.count(k), tasks))

stable = [(True, 1)] * 3
flaky = [(True, 1), (True, 2), (False, 0)]
result = compare([stable, flaky], 3)
test.assertEqual(result, ((4, 6), (2, 2), (1, 2)))
test.assertEqual(compare([[(True, 2)]], 1), ((0, 1), (0, 1), (0, 1)))
bad_pairs = [("false", 1), (True, True), (True, -1), (None, 1), None]
for rows, k in [([], 1), (None, 1), ([stable, flaky[:-1]], 3), ([stable], True),
                *[([[pair]], 1) for pair in bad_pairs]]:
    try:
        compare(rows, k)
    except ValueError:
        continue
    raise AssertionError("异常输入进入了统计")
names = ("单次", "至少一次", "全部通过")
print("，".join(f"{name} {n}/{d}" for name, (n, d) in zip(names, result, strict=True)))
