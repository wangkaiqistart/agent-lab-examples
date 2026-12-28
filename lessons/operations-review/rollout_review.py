def wait(row):
    return row["queue_ms"] + row["first_chunk_ms"]

def check(row, baseline, current):
    reasons = []
    if wait(row) > wait(baseline) * 1.2:
        reasons.append("首段慢")
    if row["rule"] != current:
        reasons.append("引用过期")
    return reasons

stable = dict(queue_ms=60, first_chunk_ms=240, speed=40, rule="r2")
pilot = dict(queue_ms=400, first_chunk_ms=150, speed=65, rule="r1")
assert pilot["speed"] > stable["speed"] and wait(pilot) == 550
assert check(pilot, stable, "r2") == ["首段慢", "引用过期"]
after = dict(queue_ms=75, first_chunk_ms=230, speed=42, rule="r2")
assert not check(after, stable, "r2")
print("试点生成更快，首段却更晚｜暂停放量｜回切复查通过")
