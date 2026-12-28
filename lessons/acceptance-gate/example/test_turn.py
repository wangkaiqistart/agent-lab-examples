from copy import deepcopy
from turn import ToolOutcome, outcome_events, close_open_tool_uses, build_request_messages

history = [{"role": "assistant", "content": [
    {"type": "tool_use", "id": "A"}, {"type": "tool_use", "id": "B"}
]}]
done = ToolOutcome("已更新价格", [{"type": "ui", "label": "价格"}])
events = list(outcome_events("apply_change", "A", done))
assert events[0]["stream_id"] == events[-1]["id"] == "A"
assert "stream_id" not in done.events[0]
assert close_open_tool_uses(history, {"A": done}) == 2
assert close_open_tool_uses(history, {"A": done}) == 0
a, b = history[-1]["content"]
assert a["tool_use_id"] == "A" and a["content"] == events[-1]["content"]
assert not a["is_error"] and b["tool_use_id"] == "B" and b["is_error"]

history.append({"role": "user", "content": "请先核查 B 的状态"})
saved = deepcopy(history)
request = build_request_messages(history)
assert history == saved and len(request) == 2
assert len(request[-1]["content"]) == 3
assert request[-1]["content"][-1]["cache_control"] == {"type": "ephemeral"}
uncached = build_request_messages(request, rolling_breakpoint=False)
assert "cache_control" not in uncached[-1]["content"][-1]
assert "cache_control" in request[-1]["content"][-1]
print("A 已回填，B 结果待核，二次补齐 0 条，原始历史未修改")
