from unittest import TestCase

test = TestCase()

def alert(events):
    done = {}
    for run, state in events:
        if type(run) is not int or run < 0:
            raise ValueError("运行编号无效")
        if state in ("running", "unknown"):
            continue
        if state not in ("ok", "failed", "manual"):
            raise ValueError("状态无效")
        if run in done and done[run] != state:
            raise ValueError("终态冲突")
        done[run] = state
    manual = sum(s == "manual" for s in done.values())
    return len(done), manual, len(done) >= 10 and manual * 10 >= len(done) * 3

rows = [(i, "manual" if i < 3 else "ok") for i in range(10)]
test.assertEqual(alert([]), (0, 0, False))
test.assertFalse(alert(rows[:8])[2])
total, count, fire = alert(rows + rows + [(11, "running"), (12, "unknown")])
test.assertTrue((total, count, fire) == (10, 3, True))
test.assertEqual(alert(rows + [(10, "failed")]), (11, 3, False))
for invalid in [(0, "ok"), (True, "manual"), (-1, "ok"), (11, "typo")]:
    try:
        alert(rows + [invalid])
    except ValueError:
        pass
    else:
        raise AssertionError("未拦截异常记录")
print(f"{total} 个终态任务中 {count} 个转人工，{'触发' if fire else '不触发'}告警")
