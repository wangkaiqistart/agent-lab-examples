from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, model_validator

Name = Annotated[str, Field(min_length=1, max_length=100)]
Model = Annotated[str, Field(min_length=1, max_length=50)]
Budget = Annotated[int, Field(ge=1, le=128000, strict=True)]
Temperature = Annotated[float, Field(ge=0, le=2, strict=True)]


class Fields(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class AgentCreate(Fields):
    name: Name
    model: Model = "demo"
    temperature: Temperature = 0.7
    max_tokens: Budget = 4096
    system_prompt: str | None = None


class AgentUpdate(Fields):
    name: Name | None = None
    model: Model | None = None
    temperature: Temperature | None = None
    max_tokens: Budget | None = None
    is_active: bool | None = Field(default=None, strict=True)
    system_prompt: str | None = None

    @model_validator(mode="after")
    def check_patch(self):
        for key in self.model_fields_set - {"system_prompt"}:
            if getattr(self, key) is None:
                raise ValueError(f"不能清空 {key}")
        return self


class AgentResponse(AgentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool
    created_at: datetime
