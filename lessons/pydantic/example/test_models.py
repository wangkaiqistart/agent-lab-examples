from pydantic import ValidationError
from tool_models import ToolCall, ToolDefinition, ToolResult
from agent_api import (
    AgentPipeline, ChatRequest, CreateAgentRequest, ToolExecuteResponse,
    ToolExecuteRequest, ChatResponse, AgentListResponse,
)
from sessions import CreateSessionRequest, SendMessageRequest, ToolCallResponse

session = CreateSessionRequest(user_message=" 查看 ", agent_name="demo")
assert session.user_message == "查看"
agent = CreateAgentRequest(name=" 查单 ", model="demo", token="仅供练习")
assert agent.name == "查单" and "token" not in agent.model_dump()
assert "token" not in agent.model_dump_json() and "仅供练习" not in agent.model_dump_json()

definition = {"name": "ping", "description": "检查可用性", "parameters": {"type": "object"}}
question = {"role": "user", "content": "能连接吗？"}
request = ChatRequest.model_validate({"messages": [question], "tools": [definition]})
assert request.tools[0].parameters == {"type": "object"}
call = ToolCall(id="call_aabb1122", name="ping", arguments={})
assert ToolExecuteRequest(call=call).call.arguments == {}
result = ToolResult(call_id=call.id, output="ok", duration_ms=1)
denied = ToolResult(call_id=call.id, error="不可用", duration_ms=0)
assert denied.output == "" and denied.error == "不可用"
reply = ToolExecuteResponse(call=call, result=result)
chat = ChatResponse(message={"role": "assistant", "content": "可以"}, tool_calls=[reply])
page = AgentListResponse(items=[dict(id=1, name="查单", status="running")],
                         total=1, page=1, page_size=10)
for obj in (request, reply, chat, page):
    assert type(obj).model_validate_json(obj.model_dump_json()) == obj
assert ChatRequest.model_validate_json('{"messages":[{"role":"user","content":"查单"}]}').tools == []

step = {"name": "prepare", "tool": definition}
assert len(AgentPipeline(steps=[step, dict(step, name="run", depends_on=["prepare"])]).steps) == 2
cases = [
    (CreateAgentRequest, dict(name=" ", model="m"), ("name",)),
    (CreateAgentRequest, dict(name="x", model=" "), ("model",)),
    (CreateAgentRequest, dict(name="x", model="m", admin=True), ("admin",)),
    (CreateAgentRequest, dict(name="x", model="m", temperature=3), ("temperature",)),
    (SendMessageRequest, dict(session_id="bad", message="好"), ("session_id",)),
    (ChatRequest, {}, ("messages",)),
    (ChatRequest, dict(messages=None), ("messages",)),
    (ChatRequest, dict(messages=[]), ("messages",)),
    (ChatRequest, dict(messages=[dict(question, role="assistant")]), ()),
    (ChatRequest, dict(messages=[dict(question, content=" ")]), ("messages", 0, "content")),
    (ChatRequest, dict(messages=[dict(question, admin=True)]), ("messages", 0, "admin")),
    (ToolDefinition, dict(definition, parameters={}), ("parameters",)),
    (ToolCall, dict(id="bad", name="ping", arguments={}), ("id",)),
    (ToolResult, dict(call_id=call.id, output=" ", error=" ", duration_ms=1), ()),
    (ToolResult, dict(call_id=call.id, output="ok", duration_ms=-1), ("duration_ms",)),
    (ToolResult, dict(call_id=call.id, output="ok", duration_ms=True), ("duration_ms",)),
    (ToolResult, dict(call_id=call.id, output="ok", duration_ms="7"), ("duration_ms",)),
    (ToolCallResponse, dict(tool_name="list", success=True, duration_ms=True), ("duration_ms",)),
    (ToolResult, dict(call_id=call.id, output="ok", duration_ms=float("inf")), ("duration_ms",)),
    (ToolExecuteResponse, dict(call=call, result=dict(result.model_dump(), call_id="call_ffffffff")), ()),
    (AgentPipeline, dict(steps=[dict(step, depends_on=["missing"])]), ()),
    (AgentPipeline, dict(steps=[step, step]), ()),
]
for model, data, location in cases:
    try:
        model.model_validate(data)
    except ValidationError as exc:
        assert [e["loc"] for e in exc.errors()] == [location]
    else:
        raise AssertionError((model.__name__, location))
print(f"JSON 往返一致，{len(cases)} 组非法输入已拒绝")
