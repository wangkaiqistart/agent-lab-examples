from math import ceil, isfinite

def capacity(samples):
    accepted = []
    for users, delays, total, oom in samples:
        if any(type(x) is not int or x <= 0 for x in (users, total)):
            continue
        if type(oom) is not int or oom != 0 or not delays or len(delays) > total:
            continue
        if any(type(d) not in (int, float) or not isfinite(d) or d < 0 for d in delays):
            continue
        p95 = sorted(delays)[ceil(.95 * len(delays)) - 1]
        if p95 <= 800 and len(delays) / total >= .99:
            accepted.append(users)
    return max(accepted, default=None)

rows = [(1, [220] * 100, 100, 0),
        (4, [800] * 95 + [1100] * 4, 100, 0),
        (8, [810] * 100, 100, 0),
        (16, [790] * 100, 100, 1)]
assert capacity(rows) == 4
assert capacity(rows[2:]) is None
assert capacity([(2, [200] * 98, 100, 0)]) is None
assert capacity([]) is None
for bad in (-1, True, None, float("nan")):
    assert capacity([(8, [bad] * 100, 100, 0)]) is None
print("合格的最高并发为 4")
