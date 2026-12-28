from unittest import TestCase

test = TestCase()

def compare(old, new, critical):
    required = {"金额", "地址", "时间"}
    if not isinstance(old, dict) or not isinstance(new, dict):
        raise ValueError("需要两份判定字典")
    if not isinstance(critical, (set, frozenset)) or not {"金额"} <= critical <= required:
        raise ValueError("关键项应包含金额，且不得超出题目清单")
    if old.keys() != required or new.keys() != required:
        raise ValueError("样本集不一致")
    if any(type(v) is not bool for v in [*old.values(), *new.values()]):
        raise ValueError("判定不明确")
    gained = {k for k in old if not old[k] and new[k]}
    lost = {k for k in old if old[k] and not new[k]}
    return gained, lost, all(new[k] for k in critical)

a = {"金额": True, "地址": False, "时间": True}
b = {"时间": True, "金额": False, "地址": True}
test.assertTrue(sum(a.values()) == sum(b.values()) == 2)
test.assertEqual(compare(a, b, {"金额"}), ({"地址"}, {"金额"}, False))
test.assertFalse(compare(b, b, {"金额"})[2])
test.assertEqual(compare(b, a, {"金额"}), ({"金额"}, {"地址"}, True))
partial = {"地址": True, "时间": True}
for old, new in [(a, {"地址": True}), ({}, {}), (partial, partial),
                 (a, dict(b, 金额="unknown")), (dict(a, 金额=1), b)]:
    try:
        compare(old, new, {"金额"})
    except ValueError:
        continue
    raise AssertionError("不完整的对照被采纳")
for invalid in [set(), {"金额", "不存在"}, None]:
    try:
        compare(b, b, invalid)
    except ValueError:
        continue
    raise AssertionError("关键项范围无效")
print("同为 2/3｜地址改善｜金额退化，暂停切换")
