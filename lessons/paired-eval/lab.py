cases = {"normal": ["R1"], "duplicate": ["R1", "R1"]}

def run(policy):
    for case, requests in cases.items():
        writes = []
        for key in requests:
            if policy == "base" and key in writes:
                continue
            writes.append(key)
        yield (policy, case, tuple(writes), len(writes) == 1)

def report(records):
    scores = {(policy, case): ok for policy, case, _, ok in records}
    required = {(p, c) for p in ["base", "candidate"] for c in cases}
    if len(scores) != len(records) or set(scores) != required:
        raise ValueError("试验组不完整或有重复")
    return [c for c in cases if scores["base", c] and not scores["candidate", c]]

rows = [*run("base"), *run("candidate")]
assert report(rows) == ["duplicate"]
for invalid in [rows[:-1], rows + rows[:1]]:
    try:
        report(invalid)
    except ValueError:
        continue
    raise AssertionError("试验组异常")
print("候选回归项 duplicate，暂不采用")
