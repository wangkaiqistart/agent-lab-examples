from copy import deepcopy
from dataclasses import dataclass, field

@dataclass
class ToolOutcome:
    result_text: str
    events: list[dict] = field(default_factory=list)
    is_error: bool = False
    blocked: str | None = None

def tool_result_block(tool_use_id: str, outcome: ToolOutcome) -> dict:

    block = {"type": "tool_result", "tool_use_id": tool_use_id}
    block.update(content=outcome.result_text, is_error=outcome.is_error)
    return block


def outcome_events(tool: str, tool_use_id: str, outcome: ToolOutcome):
    for event in deepcopy(outcome.events):
        if event["type"] == "ui":
            event["stream_id"] = tool_use_id
        yield event
    yield dict(type="tool_result", tool=tool, id=tool_use_id,
               content=outcome.result_text, is_error=outcome.is_error,
               blocked=outcome.blocked)

def close_open_tool_uses(messages: list[dict], settled: dict[str, ToolOutcome]) -> int:
    if not messages or messages[-1]["role"] != "assistant":
        return 0
    content = messages[-1]["content"]
    if not isinstance(content, list):
        return 0
    ids = [b["id"] for b in content if b.get("type") == "tool_use"]
    if not ids:
        return 0
    if len(set(ids)) != len(ids):
        raise ValueError("同一轮调用编号重复")
    results = []
    for call_id in ids:
        outcome = settled.get(call_id)
        if outcome is None:
            outcome = ToolOutcome("已中断，执行结果尚未确认", is_error=True)
        results.append(tool_result_block(call_id, outcome))
    messages.append({"role": "user", "content": results})
    return len(results)

def build_request_messages(messages, *, rolling_breakpoint=True):
    request = []
    for message in deepcopy(messages):
        body = message["content"]
        blocks = [{"type": "text", "text": body}] if isinstance(body, str) else body
        for block in blocks:
            block.pop("cache_control", None)
        message["content"] = blocks
        if request and request[-1]["role"] == message["role"] == "user":
            request[-1]["content"].extend(blocks)
        else:
            request.append(message)
    if rolling_breakpoint and len(request) >= 2 and request[-1]["content"]:
        request[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
    return request
