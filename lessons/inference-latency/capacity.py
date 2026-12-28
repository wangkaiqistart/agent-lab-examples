from math import ceil, isfinite
from unittest import TestCase

test = TestCase()

def valid_delay(value):
    return (type(value) is int and value >= 0 or
            type(value) is float and isfinite(value) and value >= 0)

def capacity(samples):
    accepted = []
    for row in samples:
        if not isinstance(row, (tuple, list)) or len(row) != 4:
            continue
        users, delays, total, oom = row
        if any(type(x) is not int or x <= 0 for x in (users, total)):
            continue
        if type(oom) is not int or oom != 0:
            continue
        if not isinstance(delays, list) or not 0 < len(delays) <= total:
            continue
        if not all(valid_delay(d) for d in delays):
            continue
        p95 = sorted(delays)[ceil(.95 * len(delays)) - 1]
        if p95 <= 800 and len(delays) * 100 >= 99 * total:
            accepted.append(users)
    return max(accepted, default=None)

rows = [(1, [220] * 100, 100, 0),
        (4, [1100] * 4 + [800] * 95, 100, 0),
        (8, [810] * 100, 100, 0),
        (16, [790] * 99, 100, 1)]
best = capacity(rows)
test.assertEqual(best, 4)
test.assertIsNone(capacity(rows[2:]))
test.assertIsNone(capacity([(2, [200] * 98, 100, 0)]))
test.assertIsNone(capacity([(2, [900] * 6 + [200] * 94, 100, 0)]))
test.assertEqual(capacity([(2, [100], 1, 0), (1, [200], 1, 0)]), 2)
test.assertIsNone(capacity([]))
for bad in (-1, True, None, "1", float("nan"), float("inf")):
    test.assertIsNone(capacity([(8, [bad] + [10] * 99, 100, 0)]))
for row in [(), (1, None, 1, 0), (1, [], 1, 0), (1, [0, 1], 1, 0),
            (True, [1], 1, 0), (1, [1], True, 0), (1, [1], 1, False)]:
    test.assertIsNone(capacity([row]))
print(f"合格的最高并发为 {best}")
