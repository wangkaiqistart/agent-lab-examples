from unittest import TestCase

test = TestCase()

def pair(calls, results):
    if any(not isinstance(cid, str) or not cid.strip() for cid, _ in calls):
        raise ValueError("缺少调用编号")
    expected = dict(calls)
    if len(expected) != len(calls):
        raise ValueError("重复请求")
    seen = {}
    for cid, order in results:
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError("缺少回执编号")
        if cid in seen or cid not in expected or order != expected[cid]:
            raise ValueError("回执不匹配")
        seen[cid] = order
    if expected.keys() != seen.keys():
        raise ValueError("缺少回执")
    return [{"role": "tool", "tool_call_id": cid, "content": seen[cid]}
            for cid, _ in calls]


calls = [("c1", "A"), ("c2", "B")]
rows = pair(calls, calls[::-1])
test.assertEqual([r["content"] for r in rows], ["A", "B"])
test.assertEqual([r["tool_call_id"] for r in rows], ["c1", "c2"])
same_order = [("q1", "A"), ("q2", "A")]
test.assertEqual([r["tool_call_id"] for r in pair(same_order, same_order[::-1])], ["q1", "q2"])
for requests, results in [
    (calls, [([], "A"), ("c2", "B")]),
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
    except ValueError as error:
        if requests[0][0] in ("", "   "):
            test.assertEqual(str(error), "缺少调用编号")  # 必须在开始匹配之前发现
        continue
    raise AssertionError("错误结果被回填")
print("c1 → A，c2 → B")
