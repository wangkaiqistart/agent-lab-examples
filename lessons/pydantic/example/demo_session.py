from datetime import datetime
from sessions import (
    AgentStatus, CreateSessionRequest, SessionResponse, ErrorResponse,
    MessageResponse, MessageRole, ToolCallResponse,
)

# 模拟：客户端发来创建会话的请求
raw_request = {
    "user_message": "帮我分析这个代码库的架构",
    "agent_name": "CodeAnalyzer",
    "model": "deepseek-v3",
    "temperature": 0.3,
}

# 服务端验证请求
try:
    request = CreateSessionRequest.model_validate(raw_request)
    print(f"请求验证通过：{request.agent_name}")
except Exception as e:
    # 验证失败 → 返回 ErrorResponse
    error = ErrorResponse(error_code="VALIDATION_ERROR", message="会话请求校验失败")
    print(error.model_dump_json(indent=2))
    raise SystemExit(1) from e

# 处理请求，构建响应
response = SessionResponse(
    session_id="sess-abc12345",
    agent_name=request.agent_name,
    model=request.model,
    status=AgentStatus.THINKING,
    messages=[
        MessageResponse(role=MessageRole.USER, content=request.user_message),
        MessageResponse(
            role=MessageRole.ASSISTANT,
            content="正在分析代码库架构，请稍候...",
        ),
    ],
    tool_calls=[
        ToolCallResponse(
            tool_name="list_files",
            params={"path": "/src"},
            result="找到 42 个文件",
            success=True,
            duration_ms=120.5,
        ),
    ],
    created_at=datetime.now(),
    token_usage=150,
)

# 返回 JSON 响应
print("\n=== API 响应 ===")
print(response.model_dump_json(indent=2))
