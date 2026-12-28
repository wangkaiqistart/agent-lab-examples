from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class CreateAgentRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    model: str = Field(default="demo-model", min_length=1, max_length=50)
    temperature: float = Field(default=0.7, ge=0, le=2, allow_inf_nan=False)

class AgentResponse(CreateAgentRequest):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    created_at: datetime
    updated_at: datetime
