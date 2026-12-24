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


events = iter([None, "已就绪"])


def fake_read():
    value = next(events)
    if value is None:
        raise TimeoutError()
    return value


assert lookup(fake_read) == "已就绪"

events = iter([None, None])
try:
    lookup(fake_read)
except LookupUnavailable as error:
    assert isinstance(error.__cause__, TimeoutError)
else:
    raise AssertionError("连续超时应交给上层处理")
