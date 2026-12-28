from unittest import TestCase

test = TestCase()

def wait(row):
    parts = row.get("queue_ms"), row.get("first_chunk_ms")
    if any(type(value) is not int or value < 0 for value in parts):
        return None
    return sum(parts)

def check(row, baseline, current):
    reasons = []
    observed, reference = wait(row), wait(baseline)
    if observed is None or reference is None:
        reasons.append("等待未知")
    elif observed * 5 > reference * 6:
        reasons.append("首段慢")
    if row.get("rule") != current:
        reasons.append("引用过期")
    return reasons

stable = dict(queue_ms=60, first_chunk_ms=240, speed=40, rule="r2")
pilot = dict(queue_ms=400, first_chunk_ms=150, speed=65, rule="r1")
reasons = check(pilot, stable, "r2")
test.assertEqual(wait(stable), 300)
test.assertEqual(wait(pilot), 550)
test.assertGreater(pilot["speed"], stable["speed"])
test.assertEqual(reasons, ["首段慢", "引用过期"])
edge = dict(pilot, queue_ms=210, rule="r2")
test.assertEqual(wait(edge), 360)
test.assertFalse(check(edge, stable, "r2"))
test.assertEqual(check(dict(edge, queue_ms=211), stable, "r2"), ["首段慢"])
test.assertEqual(check(dict(edge, rule="r1"), stable, "r2"), ["引用过期"])
for broken in ({}, dict(stable, queue_ms=-1), dict(stable, first_chunk_ms=True)):
    test.assertIn("等待未知", check(broken, stable, "r2"))
    test.assertIn("等待未知", check(stable, broken, "r2"))
after = dict(queue_ms=75, first_chunk_ms=230, speed=42, rule="r2")
recheck = check(after, stable, "r2")
test.assertEqual(wait(after), 305)
test.assertFalse(recheck)
action = "暂停放量" if reasons else "继续放量"
result = "通过" if not recheck else "未通过"
print(f"试点生成更快，首段却更晚｜{action}｜回切复查{result}")
