def pair(calls, results):
    if any(not isinstance(cid, str) or not cid.strip() for cid, _ in calls):
        raise ValueError("缺少调用编号")
    expected = dict(calls)
    if len(expected) != len(calls):
        raise ValueError("重复请求")
    seen = {}
    for cid, order in results:
        if cid in seen or cid not in expected or order != expected[cid]:
            raise ValueError("回执不匹配")
        seen[cid] = order
    if expected.keys() != seen.keys():
        raise ValueError("缺少回执")
    return [{"role": "tool", "tool_call_id": cid, "content": seen[cid]}
            for cid, _ in calls]

calls = [("c1", "A"), ("c2", "B")]
rows = pair(calls, calls[::-1])
assert [r["content"] for r in rows] == ["A", "B"]
assert [r["tool_call_id"] for r in rows] == ["c1", "c2"]
for requests, results in [
    (calls, calls[:1]),
    (calls, calls * 2),
    (calls, [("c1", "B"), ("c2", "A")]),
    (calls, [("c1", "A"), ("c3", "B")]),
    (calls * 2, calls),
    ([("", "A")], [("", "A")]),
    ([("   ", "A")], [("   ", "A")]),
]:
    try:
        pair(requests, results)
    except ValueError:
        continue
    raise AssertionError("错误结果被回填")
print("c1 → A，c2 → B")
