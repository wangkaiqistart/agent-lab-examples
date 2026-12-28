from datetime import datetime
from enum import Enum
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, model_validator

Name = Annotated[str, Field(min_length=1, max_length=50)]
ModelName = Annotated[str, Field(min_length=1)]
Description = Annotated[str, Field(max_length=500)]
Temperature = Annotated[float, Field(ge=0, le=2, strict=True)]
Prompt = Annotated[str, Field(max_length=8000)]
ToolNames = list[Annotated[str, Field(min_length=1)]]

class AgentStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"

class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

class CreateAgentRequest(Input):
    name: Name
    model: ModelName = "gpt-4o"
    temperature: Temperature = 0.7
    tools: ToolNames = Field(default_factory=list)
    description: Description = ""
    system_prompt: Prompt = ""

class UpdateAgentRequest(Input):
    name: Name | None = None
    model: ModelName | None = None
    temperature: Temperature | None = None
    tools: ToolNames | None = None
    status: AgentStatus | None = None
    description: Description | None = None
    system_prompt: Prompt | None = None

    @model_validator(mode="after")
    def check_patch(self):
        if not self.model_fields_set:
            raise ValueError("请至少提供一项修改")
        if any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("修改字段不能为 null")
        return self

class AgentResponse(BaseModel):
    id: int
    name: Name
    status: AgentStatus
    model: ModelName
    description: Description
    tools: ToolNames
    temperature: Temperature
    system_prompt: Prompt
    created_at: datetime
    updated_at: datetime = Field(description="最后一次写入时间，含时区")

class AgentListResponse(BaseModel):
    items: list[AgentResponse]
    page: int
    page_size: int
    total: int
