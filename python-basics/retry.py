"""第二次仍超时才转换异常。其他输入错误不要重试。"""


class LookupUnavailable(Exception):
    pass


def lookup(read):
    """只重试可恢复的查询超时。
    连续失败时抛出业务异常，保留原始原因。"""
    for attempt in (1, 2):
        try:
            result = read()
        except TimeoutError as error:
            if attempt == 2:
                raise LookupUnavailable("查询连续超时") from error
        else:
            return result


events = iter([TimeoutError("首次查询"), "已就绪"])


def fake_read():
    value = next(events)
    if isinstance(value, TimeoutError):
        raise value
    return value


answer = lookup(fake_read)
assert answer == "已就绪"

last = TimeoutError("重试")
events = iter([TimeoutError("首次查询"), last])
try:
    lookup(fake_read)
except LookupUnavailable as error:
    assert error.__cause__ is last
else:
    raise AssertionError("连续超时应交给上层处理")
