"""即使算式正确，输入项仍然可能来自错误的字段。"""


def check(amount, remaining, unit, coupon):
    """数量和单价反过来也能得到相同的乘积。
    核对每项输入才能识别这种错误。"""
    facts = (remaining, unit, coupon) == (9, 8, 10)
    return facts and amount == remaining * unit - coupon


assert check(62, 9, 8, 10)
assert not check(62, 8, 9, 10)
assert not check(72, 9, 8, 10)
