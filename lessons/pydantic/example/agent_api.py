from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator
from sessions import ErrorResponse, MessageRole
from tool_models import ToolCall, ToolDefinition, ToolResult

class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"

class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: SecretStr | None = Field(default=None, exclude=True)

class CreateAgentRequest(Request):
    name: str = Field(min_length=1, max_length=50, description="显示名称")
    model: str = Field(min_length=1, description="逻辑模型名")
    system_prompt: str = Field(default="", max_length=8000)
    temperature: float = Field(default=0.7, ge=0, le=2, description="采样温度")

    @field_validator("name", "model", mode="before")
    @classmethod
    def normalize(cls, value):
        return value.strip() if isinstance(value, str) else value

class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    role: MessageRole
    content: str = Field(min_length=1, max_length=10000)

class ChatRequest(Request):
    messages: list[Message] = Field(min_length=1, description="最后一条来自用户")
    tools: list[ToolDefinition] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_question(self):
        if self.messages[-1].role != MessageRole.USER:
            raise ValueError("最后一条必须是用户提问")
        return self

class ToolExecuteRequest(Request):
    call: ToolCall = Field(description="要执行的工具调用")

class ToolExecuteResponse(BaseModel):
    call: ToolCall
    result: ToolResult

    @model_validator(mode="after")
    def check_id(self):
        if self.call.id != self.result.call_id:
            raise ValueError("结果与调用编号不一致")
        return self

class ChatResponse(BaseModel):
    message: Message
    tool_calls: list[ToolExecuteResponse] = Field(default_factory=list)

class AgentResponse(BaseModel):
    id: int = Field(gt=0)
    name: str
    status: AgentStatus

class AgentListResponse(BaseModel):
    items: list[AgentResponse]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)

class PipelineStep(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1)
    tool: ToolDefinition
    depends_on: list[str] = Field(default_factory=list)

class AgentPipeline(BaseModel):
    model_config = ConfigDict(extra="forbid")
    steps: list[PipelineStep]

    @model_validator(mode="after")
    def require_known_steps(self):
        names = {step.name for step in self.steps}
        if len(names) != len(self.steps):
            raise ValueError("步骤名称重复")
        for step in self.steps:
            if not set(step.depends_on) <= names:
                raise ValueError("引用了不存在的步骤")
        return self
