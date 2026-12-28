from datetime import date, timedelta
from unittest import TestCase

test = TestCase()

checks = {
    "三箱，每箱四件": str(3 * 4),
    "2024-02-28 的次日": (date(2024, 2, 28) + timedelta(days=1)).isoformat(),
    "90 分钟折合多少秒": str(90 * 60),
    "至少一辆车到达": str(any([False, True])),
    "两件都已签收": str(all([True, False])),
}
def grade(answers):
    by_id = dict(answers)
    if len(by_id) != len(answers) or by_id.keys() != checks.keys():
        raise ValueError("题集不匹配")
    return [by_id[key] == expected for key, expected in checks.items()]

first = list(zip(checks, ["12", "2024-03-01", "540", "True", "False"], strict=True))
second = list(zip(checks, ["12", "2024-02-29", "5400", "False", "False"], strict=True))
a, b = grade(first), grade(second[::-1])
test.assertEqual(b, grade(second))
improved = sum(not x and y for x, y in zip(a, b, strict=True))
worse = sum(x and not y for x, y in zip(a, b, strict=True))
test.assertTrue((improved, worse) == (2, 1))
for bad in (first[:-1], first + first[:1], first + [("新题", "0")]):
    try:
        grade(bad)
    except ValueError:
        continue
    raise AssertionError("题集不匹配仍汇总")
print(f"样本 {len(a)}｜答对 {sum(a)} → {sum(b)}｜改善 {improved}｜退化 {worse}")
