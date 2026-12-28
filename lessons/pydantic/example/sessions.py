from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field

def now():
    return datetime.now(timezone.utc)

SessionId = Annotated[str, Field(pattern=r"^sess-[A-Za-z0-9]{8}$")]
Text = Annotated[str, Field(min_length=1, max_length=10000)]
AgentName = Annotated[str, Field(min_length=1, max_length=50)]

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"

class AgentStatus(str, Enum):
    IDLE = "idle"
    WAITING_USER = "waiting_user"
    THINKING = "thinking"
    EXECUTING = "executing"
    ERROR = "error"
    COMPLETED = "completed"

class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

class CreateSessionRequest(Input):
    agent_name: AgentName
    user_message: Text
    model: Literal["gpt-4o", "gpt-3.5-turbo", "claude-3", "deepseek-v3"] = "gpt-4o"
    system_prompt: str | None = Field(default=None, max_length=8000)
    temperature: float = Field(default=0.7, ge=0, le=2)

class SendMessageRequest(Input):
    message: Text
    session_id: SessionId

class MessageResponse(BaseModel):
    timestamp: datetime = Field(default_factory=now)
    content: Text
    role: MessageRole

class ToolCallResponse(BaseModel):
    timestamp: datetime = Field(default_factory=now)
    tool_name: str
    success: bool
    duration_ms: float = Field(strict=True, ge=0, allow_inf_nan=False)
    params: dict = Field(default_factory=dict)
    result: str | None = None

class SessionResponse(BaseModel):
    session_id: SessionId
    created_at: datetime
    updated_at: datetime = Field(default_factory=now)
    status: AgentStatus
    agent_name: AgentName
    model: str
    token_usage: int | None = Field(default=None, ge=0, strict=True)
    messages: list[MessageResponse] = Field(default_factory=list, description="按发送顺序保存的消息")
    tool_calls: list[ToolCallResponse] = Field(default_factory=list, description="工具调用记录")

class SessionListResponse(BaseModel):
    sessions: list[SessionResponse]
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    total: int = Field(ge=0)

class ErrorResponse(BaseModel):
    timestamp: datetime = Field(default_factory=now)
    message: str
    error_code: str
    detail: str | None = None
