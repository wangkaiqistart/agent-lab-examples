"""工具可能乱序返回。先检查双侧唯一性，再按调用编号对齐。"""


def align(calls, results):
    """回复可以乱序送达，按请求编号重新匹配。
    重复结果或漏回都不应当被拼入消息历史。"""
    ids = [call.get("id") for call in calls]
    returned = [item.get("tool_call_id") for item in results]
    # 两边都缺编号，也可能碰巧比较相等。先检查编号，再建立映射。
    if any(not isinstance(key, str) or not key.strip() for key in ids + returned):
        return "unmatched"
    replies = {item["tool_call_id"]: item["content"] for item in results}
    if len(set(ids)) != len(ids) or len(replies) != len(results):
        return "duplicate"
    if set(ids) != set(replies):
        return "unmatched"
    return [(call["order"], replies[call["id"]]) for call in calls]


calls = [{"id": "x", "order": "A7"}, {"id": "y", "order": "B3"}]
results = [{"tool_call_id": "y", "content": "在途"}, {"tool_call_id": "x", "content": "签收"}]
assert align(calls, results) == [("A7", "签收"), ("B3", "在途")]
assert align(calls, results[:1]) == "unmatched"
assert align(calls, results * 2) == "duplicate"
