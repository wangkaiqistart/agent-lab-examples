from pydantic import BaseModel, Field, ConfigDict, field_validator
from datetime import datetime
from typing import Optional
from enum import Enum

# ===== 枚举类型 =====
class AgentStatus(str, Enum):
    """Agent 运行状态"""
    IDLE = "idle"
    THINKING = "thinking"
    EXECUTING = "executing"
    WAITING_USER = "waiting_user"
    COMPLETED = "completed"
    ERROR = "error"

class MessageRole(str, Enum):
    """消息角色"""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"

# ===== 请求模型 =====
class CreateSessionRequest(BaseModel):
    """创建 Agent 会话请求"""
    model_config = ConfigDict(extra="forbid")

    user_message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="用户的初始消息",
    )
    agent_name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Agent 名称",
    )
    model: str = Field(
        default="gpt-4o",
        pattern=r"^(gpt-4o|gpt-3.5-turbo|claude-3|deepseek-v3)$",
        description="使用的模型",
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
    )
    system_prompt: Optional[str] = Field(
        default=None,
        max_length=8000,
        description="自定义系统提示（可选）",
    )

    @field_validator("user_message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if v.strip() == "":
            raise ValueError("消息不能全是空白字符")
        return v.strip()

class SendMessageRequest(BaseModel):
    """发送消息到已有会话"""
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(
        ...,
        pattern=r"^sess-[a-zA-Z0-9]{8}$",
        description="会话 ID",
    )
    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="用户消息",
    )

# ===== 响应模型 =====
class MessageResponse(BaseModel):
    """单条消息响应"""
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)

class ToolCallResponse(BaseModel):
    """工具调用记录"""
    tool_name: str
    params: dict = Field(default_factory=dict)
    result: Optional[str] = None
    success: bool = False
    duration_ms: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.now)

class SessionResponse(BaseModel):
    """会话详情响应"""
    session_id: str
    agent_name: str
    model: str
    status: AgentStatus
    messages: list[MessageResponse] = Field(default_factory=list)
    tool_calls: list[ToolCallResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime = Field(default_factory=datetime.now)
    token_usage: int = Field(default=0, description="累计 token 消耗")

class SessionListResponse(BaseModel):
    """会话列表响应"""
    total: int
    sessions: list[SessionResponse]
    page: int = 1
    page_size: int = 20

class ErrorResponse(BaseModel):
    """统一错误响应"""
    error_code: str
    message: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
