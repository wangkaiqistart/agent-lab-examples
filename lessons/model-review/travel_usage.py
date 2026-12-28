from unittest import TestCase

test = TestCase()

def reconcile(records, expected=(("主模型", "r1"), ("备用", "r1"))):
    usage = {}
    for provider, request, tokens in records:
        if any(not isinstance(value, str) or not value.strip() for value in (provider, request)):
            return "待核对"
        key = (provider, request)
        if tokens is not None:
            if type(tokens) is not int or tokens < 0:
                raise ValueError("无效用量")
            if usage.get(key) not in (None, tokens):
                raise ValueError("回执冲突")
            usage[key] = tokens
        else:
            usage.setdefault(key, None)
    if not usage or set(usage) != set(expected) or None in usage.values():
        return "待核对"
    return sum(usage.values())


rows = [("主模型", "r1", 20), ("备用", "r1", 15)]
test.assertEqual(reconcile(rows + rows), 35)
test.assertEqual(reconcile(rows[:1]), "待核对")
test.assertEqual(reconcile([("主模型", None, 7)] * 2), "待核对")
test.assertEqual(reconcile([("主模型", " ", 7)]), "待核对")
test.assertEqual(reconcile([("主模型", "r1", None), *rows]), 35)
test.assertEqual(reconcile(rows + [("备用", "r2", None)]), "待核对")
pending = [rows[0], ("备用", "r1", None)]
test.assertEqual(reconcile(pending), "待核对")
test.assertEqual(reconcile(pending + [("备用", "r1", 0)]), 20)
test.assertEqual(reconcile(rows + pending), 35)  # 迟到的未知值不能抹掉已知数值
test.assertEqual(reconcile([("主模型", "r1", 7), ("主模型", "r2", 7)],
                 expected=[("主模型", "r1"), ("主模型", "r2")]), 14)
for bad, expected_error in [(22, "回执冲突"), (-1, "无效用量"), (True, "无效用量")]:
    try:
        reconcile(rows + [("主模型", "r1", bad)])
    except ValueError as error:
        test.assertEqual(str(error), expected_error)
    else:
        raise AssertionError("错误回执没有被发现")
print("两次请求合计 35｜缺失用量待核对")
