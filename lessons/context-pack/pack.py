def pack(required, groups, window, reserve):
    available = window - reserve - sum(map(len, required))
    if available < 0:
        raise ValueError("必选信息超限")
    selected = list(required)
    for group in groups:
        cost = sum(map(len, group))
        if cost <= available:
            selected.extend(group)
            available -= cost
    return selected

base = ["修复到期判断", "不改原测试"]
test = ["call:t1", "result:t1:预期假，实际真"]
more = [test, ["now <= expires"], ["日志" * 500]]
exact = sum(map(len, base + test)) + 20
assert pack(base, more, exact, 20) == base + test
short = pack(base, more, exact - 1, 20)
assert not set(short).intersection(test)
try:
    pack(base, more, 20, 20)
except ValueError:
    pass
else:
    raise AssertionError("应当在请求模型前停止")
print("保留成对证据，超长日志已省略")
