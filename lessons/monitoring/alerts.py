def alert(events):
    done = {}
    for run, state in events:
        if state not in {"ok", "failed", "manual"}:
            continue
        if run in done and done[run] != state:
            raise ValueError("终态冲突")
        done[run] = state
    manual = sum(s == "manual" for s in done.values())
    return len(done), manual, len(done) >= 10 and manual * 10 >= len(done) * 3

rows = [(i, "manual" if i < 3 else "ok") for i in range(10)]
assert alert([]) == (0, 0, False)
assert not alert(rows[:8])[2]
assert alert(rows + rows + [(11, "running")]) == (10, 3, True)
assert not alert(rows + [(10, "ok")])[2]
try:
    alert(rows + [(0, "ok")])
except ValueError:
    pass
else:
    raise AssertionError("未发现冲突终态")
print("10 个终态任务中 3 个转人工，触发告警")
