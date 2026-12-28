from datetime import UTC, datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator

class Input(BaseModel):
    # 不接受拼错的参数名，也不把字符串、布尔值悄悄转成数值。
    model_config = ConfigDict(extra="forbid", strict=True)

class ChatMessage(Input):
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1)

    @field_validator("content")
    @classmethod
    def keep_indentation(cls, value):
        if not value.strip():
            raise ValueError("请填写消息正文")
        return value

class ChatRequest(Input):
    """这两个接口都接受新的用户提问，不续写已有的助手回答。"""
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)
    model: str | None = None
    stream: bool = False
    max_tokens: int = Field(default=4096, ge=1, le=16384)
    temperature: float = Field(default=0.7, ge=0, le=2, allow_inf_nan=False)

    @field_validator("messages")
    @classmethod
    def last_is_question(cls, history):
        if history[-1].role != "user":
            raise ValueError("对话应以用户提问结束")
        return history

class ChatResponse(BaseModel):
    id: str
    content: str
    model: str
    usage: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

class ChatError(BaseModel):
    error: str
    message: str
    model: str | None = None

class HealthResponse(BaseModel):
    environment: str
    uptime_seconds: int
    models_available: int
    status: Literal["degraded", "healthy"]
    version: str

class ModelInfo(BaseModel):
    provider: str
    description: str
    name: str
    id: str

class ModelListResponse(BaseModel):
    default: str
    total: int
    models: list[ModelInfo]
