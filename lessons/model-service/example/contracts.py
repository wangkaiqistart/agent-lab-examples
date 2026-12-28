from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["system", "user", "assistant", "tool"]
    content: str
    name: str | None = None
    tool_call_id: str | None = None

class JsonSchemaSpec(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,63}$")
    schema_: dict[str, Any] = Field(alias="schema")
    strict: bool = True

class ResponseFormat(BaseModel):
    type: Literal["text", "json_object", "json_schema"] = "text"
    json_schema: JsonSchemaSpec | None = None

    @model_validator(mode="after")
    def validate_schema(self) -> "ResponseFormat":
        if self.type == "json_schema" and self.json_schema is None:
            raise ValueError("json_schema is required when type=json_schema")
        if self.type != "json_schema" and self.json_schema is not None:
            raise ValueError("json_schema is only valid when type=json_schema")
        return self

class GenerationConfig(BaseModel):
    temperature: float | None = Field(default=None, ge=0, le=2)
    top_p: float | None = Field(default=None, gt=0, le=1)
    max_output_tokens: int | None = Field(default=None, ge=1)
    stop: list[str] = Field(default_factory=list, max_length=8)

class CallContext(BaseModel):
    tenant_id: str
    user_id: str | None = None
    run_id: str | None = None
    step_id: str | None = None
    trace_id: str
    idempotency_key: str | None = None

class ModelRequest(BaseModel):
    model: str = "agent-default"
    messages: list[Message] = Field(min_length=1)
    generation: GenerationConfig = Field(default_factory=GenerationConfig)
    response_format: ResponseFormat = Field(default_factory=ResponseFormat)
    stream: bool = False
    prompt_name: str | None = None
    prompt_version: str | None = None
    context: CallContext
    metadata: dict[str, str] = Field(default_factory=dict)
