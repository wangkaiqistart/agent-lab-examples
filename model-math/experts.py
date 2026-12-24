"""共享部分只计一次。全量权重与单枚 Token 激活量口径不同。"""

total = 20 + 8 * 10
active = 20 + 2 * 10
assert (total, active) == (100, 40)
