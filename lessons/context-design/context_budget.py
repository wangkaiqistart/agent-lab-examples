from unittest import TestCase

test = TestCase()

parts = [("规则", 120, True), ("状态", 80, True), ("工具", 260, True),
         ("检索", 320, False), ("记忆", 60, False), ("历史", 170, False)]

def pack(window, reserve, groups=parts):
    if type(window) is not int or type(reserve) is not int or not 0 <= reserve <= window:
        raise ValueError("预留额度无效")
    remaining = window - reserve
    keep, drop = [], []
    for name, size, required in sorted(groups, key=lambda row: not row[2]):
        if type(size) is not int or size < 0 or type(required) is not bool:
            raise ValueError("分组的额度或必选标记无效")
        if size <= remaining:
            keep.append(name)
            remaining -= size
        elif required:
            raise ValueError(name)
        else:
            drop.append(name)
    return keep, drop, remaining

keep, drop, left = pack(1000, 200)
test.assertEqual(left, 20)
test.assertEqual(keep, ["规则", "状态", "工具", "检索"])
test.assertEqual(pack(1000, 200, parts[3:] + parts[:3]), (keep, drop, left))
try:
    pack(500, 200)
except ValueError as exc:
    test.assertEqual(str(exc), "工具")
else:
    raise AssertionError("遗漏必选证据")
for invalid in (-1, True, 1.5):
    try:
        pack(100, 10, [("历史", invalid, False)])
    except ValueError:
        continue
    raise AssertionError("无效额度被接受")
print(f"保留 {len(keep)} 组｜舍弃 {'、'.join(drop)}｜预留回复 200")
