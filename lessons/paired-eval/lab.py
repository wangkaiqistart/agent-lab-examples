from unittest import TestCase

test = TestCase()

cases = {"normal": ("R1",), "duplicate": ("R1", "R1")}
policies = ("base", "candidate")

def run(policy):
    for case, requests in cases.items():
        writes = []
        for key in requests:
            if policy == "base" and key in writes:
                continue
            writes.append(key)
        yield policy, case, tuple(writes), len(writes) == 1

def report(records):
    required = {(p, c) for p in policies for c in cases}
    scores = {}
    for policy, case, writes, ok in records:
        key = (policy, case)
        if key not in required or key in scores:
            raise ValueError("计划外结果或重复提交")
        if not isinstance(writes, tuple) or ok is not (writes == ("R1",)):
            raise ValueError("判定与实际记录不符")
        scores[key] = ok
    if set(scores) != required:
        raise ValueError("缺少计划中的运行")
    return [c for c in cases if scores["base", c] and not scores["candidate", c]]

rows = [*run("base"), *run("candidate")]
lost = report(rows)
test.assertEqual(lost, ["duplicate"])
test.assertEqual(report(reversed(rows)), lost)
for invalid in [rows[:-1], rows[::2], rows + rows[:1],
                rows + [("base", "other", ("R1",), True)],
                rows[:-1] + [("candidate", "duplicate", ("R1", "R1"), True)],
                rows[:-1] + [("candidate", "duplicate", ("R1", "R1"), 0)]]:
    try:
        report(invalid)
    except ValueError:
        continue
    raise AssertionError("异常记录被采纳")
print(f"候选回归项 {','.join(lost)}，暂不采用")
