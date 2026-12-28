from pydantic import ValidationError
from sessions import (
    AgentStatus, CreateSessionRequest, ErrorResponse, MessageResponse,
    SendMessageRequest, SessionResponse, SessionListResponse, ToolCallResponse, now,
)

created = now()
request = CreateSessionRequest.model_validate_json(
    '{"agent_name":"仓库助手","user_message":" 入口文件在哪？ ","temperature":0.3}'
)
session = SessionResponse(
    session_id="sess-abc12345", created_at=created, status=AgentStatus.COMPLETED,
    agent_name=request.agent_name, model=request.model,
    messages=[MessageResponse(role="user", content=request.user_message),
              MessageResponse(role="assistant", content="在 src 目录下。")],
    tool_calls=[ToolCallResponse(tool_name="list_files", params={"path": "src"},
                                 success=True, duration_ms=12, result="main.py")],
)
page = SessionListResponse(sessions=[session], total=1)
copy = SessionListResponse.model_validate_json(page.model_dump_json())
assert page == copy and copy.sessions[0].token_usage is None
assert copy.sessions[0].messages[0].content == "入口文件在哪？"
assert copy.sessions[0].tool_calls[0].result == "main.py"
assert session.created_at.tzinfo is not None
try:
    SendMessageRequest(session_id=session.session_id, message="   ")
except ValidationError as exc:
    assert exc.errors()[0]["loc"] == ("message",)
    error = ErrorResponse(error_code="EMPTY_MESSAGE", message="请填写提问")
    assert "请填写提问" in error.model_dump_json()
else:
    raise AssertionError("空消息被追加")
print(page.model_dump_json(indent=2))
