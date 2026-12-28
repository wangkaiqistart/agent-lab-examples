"""已知证据互相矛盾时应停下核对，不能直接引用第一份。"""


def choose(ticket, values, retries, public_allowed):
    """先看票种和证据，再看是否还有重写预算和可用来源。
    冲突不靠反复搜索自动消失。"""
    if not isinstance(ticket, str) or not ticket.strip():
        return "ask"
    distinct = set(values)
    if len(distinct) > 1:
        return "conflict"
    if distinct:
        return "cite"
    if type(retries) is not int or retries <= 0:
        return "insufficient"
    return "public_manual" if public_allowed is True else "rewrite_internal"


assert choose(None, [], 1, True) == "ask"
assert choose("普通", [1, 2], 1, True) == "conflict"
assert choose("普通", [1], 0, False) == "cite"
assert choose("普通", [], 1, True) == "public_manual"
assert choose("普通", [], 1, False) == "rewrite_internal"
assert choose("普通", [], 0, True) == "insufficient"
