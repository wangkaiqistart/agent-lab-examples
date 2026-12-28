"""请求 / 响应模型"""
from pydantic import BaseModel, Field
from datetime import datetime

class CreateAgentRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    model: str = Field(default="gpt-4o")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)

class AgentResponse(BaseModel):
    id: int
    name: str
    model: str
    temperature: float
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
