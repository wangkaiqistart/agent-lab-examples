"""按左闭右开区间检查到期时刻。旧函数专门用来复现错误。"""


def old(now, start=10, end=20):
    return start <= now <= end


def new(now, start=10, end=20):
    return start <= now < end


cases = [(9, False), (10, True), (19, True), (20, False), (21, False)]


def failures(fn):
    return [t for t, expected in cases if fn(t) != expected]


assert failures(old) == [20]
assert failures(new) == []
