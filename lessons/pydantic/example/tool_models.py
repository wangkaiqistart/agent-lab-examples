from pydantic import BaseModel, ConfigDict, Field, model_validator

class ToolDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    parameters: dict = Field(min_length=1)

class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^call_[a-f0-9]{8}$")
    name: str = Field(min_length=1, pattern=r"\S")
    arguments: dict

class ToolResult(BaseModel):
    call_id: str
    output: str = ""
    error: str | None = None
    duration_ms: float = Field(strict=True, ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def check_content(self):
        if not self.output.strip() and not (self.error or "").strip():
            raise ValueError("结果和错误不能同时为空")
        return self
