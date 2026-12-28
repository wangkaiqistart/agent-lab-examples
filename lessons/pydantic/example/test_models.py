from pydantic import ValidationError
from tool_models import ToolCall, ToolDefinition, ToolResult
from agent_api import (AgentPipeline, ChatRequest, CreateAgentRequest, ToolExecuteResponse)
from sessions import CreateSessionRequest

session = CreateSessionRequest(user_message=" 查看 ", agent_name="demo")
assert session.user_message == "查看"
agent = CreateAgentRequest(name=" 查单 ", model="demo", token="demo")
assert agent.name == "查单" and "token" not in agent.model_dump()
body = '{"messages":[{"role":"user","content":"查单"}],"tools":[]}'
request = ChatRequest.model_validate_json(body)
assert ChatRequest.model_validate_json(request.model_dump_json()) == request

name = "find"
ToolDefinition(name=name, description="查询", parameters={"type": "object"})
call = ToolCall(id="call_aabb1122", name=name, arguments={})
result = ToolResult(call_id=call.id, output="ok", duration_ms=1)
ToolExecuteResponse(call=call, result=result)
tool = ToolDefinition(name="read", description="读取", parameters={"type": "object"})
failures = [
    (CreateAgentRequest, dict(name="   ", model="demo")),
    (CreateAgentRequest, dict(name="demo", model="demo", extra=True)),
    (ChatRequest, {}),
    (ChatRequest, dict(messages=None)),
    (ChatRequest, dict(messages=[{"role": "assistant", "content": "回答"}])),
    (ToolExecuteResponse, dict(call=call, result=result.model_copy(update={"call_id": "other"}))),
    (AgentPipeline, dict(steps=[dict(name="b", tool=tool, depends_on=["missing"])])),
    (ToolDefinition, dict(name=name, description="查询", parameters={})),
    (ToolCall, dict(id="unknown", name=name, arguments={})),
    (ToolResult, dict(call_id=call.id, output="", duration_ms=1)),
    (ToolResult, dict(call_id=call.id, output="ok", duration_ms=-1)),
]
for model, data in failures:
    try:
        model(**data)
    except ValidationError:
        continue
    raise AssertionError(data)
print(f"JSON 往返一致，{len(failures)} 组非法输入已拒绝")
