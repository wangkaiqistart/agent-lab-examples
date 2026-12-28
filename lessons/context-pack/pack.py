from unittest import TestCase

checks = TestCase()

def pack(required, groups, window, reserve):
    if any(type(n) is not int or n < 0 for n in (window, reserve)):
        raise ValueError("预算无效")
    # 两轮都要读这些材料。先保存一份，避免校验时把迭代器耗尽。
    required = list(required)
    groups = [list(group) for group in groups]
    used = set()
    for group in groups:
        if len(group) == 1 and not group[0].startswith(("call:", "result:")):
            continue
        key = group[0].removeprefix("call:") if group else ""
        if (len(group) != 2 or not key.strip() or ":" in key or key in used
                or group[0] != f"call:{key}" or not group[1].startswith(f"result:{key}:")
                or not group[1].split(":", 2)[2].strip()):
            raise ValueError("工具记录不完整")
        used.add(key)
    left = window - reserve - sum(map(len, required))
    if left < 0:
        raise ValueError("必选信息超限")
    selected = required.copy()
    for group in groups:
        cost = sum(map(len, group))
        if cost <= left:
            selected.extend(group)
            left -= cost
    return selected

base = ["修复到期判断", "不改原测试"]
test = ["call:t1", "result:t1:预期假，实际真"]
code = ["now <= expires"]
more = [test, code, ["日志" * 500]]
exact = sum(map(len, base + test)) + 20
checks.assertEqual(pack(base, more, exact, 20), base + test)
checks.assertEqual(pack(iter(base), map(iter, more), exact, 20), base + test)
checks.assertEqual(pack(base, more, exact - 1, 20), base + code)
for groups, window, reserve, reason in [
    (more, 20, 20, "必选信息超限"), (more, 100, -1, "预算无效"),
    ([test[:1]], 100, 0, "工具记录不完整"),
    ([test[1:]], 0, 0, "工具记录不完整"),
    ([["call:t1", "result:t2:通过"]], 0, 0, "工具记录不完整"),
    ([test, test], 100, 0, "工具记录不完整"),
]:
    try:
        pack(base, groups, window, reserve)
    except ValueError as exc:
        checks.assertEqual(str(exc), reason)
    else:
        raise AssertionError(reason)
print("保留成对证据，超长日志已省略")
