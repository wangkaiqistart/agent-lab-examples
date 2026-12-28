from pydantic import BaseModel, Field, ConfigDict, model_validator
from datetime import datetime
from enum import Enum

class AgentStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"

class CreateAgentRequest(BaseModel):
    """创建 Agent 的请求体"""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=50, examples=["CodeReviewer"])
    description: str = Field(default="", max_length=500)
    model: str = Field(default="gpt-4o", min_length=1, examples=["gpt-4o", "deepseek-v3"])
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    tools: list[str] = Field(default_factory=list)
    system_prompt: str = Field(default="", max_length=8000)

class UpdateAgentRequest(BaseModel):
    """只更新显式传入的字段。"""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def check_patch(self):
        if not self.model_fields_set or any(getattr(self, k) is None for k in self.model_fields_set):
            raise ValueError("至少传一个字段，且不能显式传 null")
        return self

    name: str | None = Field(default=None, min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=500)
    model: str | None = Field(default=None, min_length=1)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    tools: list[str] | None = None
    system_prompt: str | None = Field(default=None, max_length=8000)
    status: AgentStatus | None = None

class AgentResponse(BaseModel):
    """Agent 的响应体"""
    id: int
    name: str
    description: str
    model: str
    temperature: float
    tools: list[str]
    system_prompt: str
    status: AgentStatus
    created_at: datetime
    updated_at: datetime

class AgentListResponse(BaseModel):
    """Agent 列表响应"""
    total: int
    page: int
    page_size: int
    items: list[AgentResponse]
