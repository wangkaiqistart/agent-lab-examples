from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Label = Annotated[str, Field(min_length=1, pattern=r"\S")]
Probability = Annotated[float, Field(gt=0, le=1)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class CallContext(Contract):
    # 在认证之后由宿主生成。不要从用户消息里提取这些字段。
    tenant_id: Label
    trace_id: Label
    run_id: Label | None = None
    step_id: Label | None = None
    user_id: Label | None = None
    idempotency_key: Label | None = None


class Message(Contract):
    content: Label
    role: Literal["user", "assistant", "system", "tool"]
    tool_call_id: Label | None = None
    name: Label | None = None

    @model_validator(mode="after")
    def tool_reference(self):
        if (self.role == "tool") != (self.tool_call_id is not None):
            raise ValueError("仅工具回执需要关联调用编号")
        return self


class GenerationConfig(Contract):
    max_output_tokens: int | None = Field(default=None, gt=0)
    stop: list[Label] = Field(default_factory=list, max_length=8)
    top_p: Probability | None = None
    temperature: float | None = Field(default=None, ge=0, le=2)


class JsonSchemaSpec(Contract):
    schema_: dict = Field(alias="schema")
    name: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
    strict: bool = True


class ResponseFormat(Contract):
    json_schema: JsonSchemaSpec | None = None
    type: Literal["json_object", "json_schema", "text"] = "text"

    @model_validator(mode="after")
    def format_matches(self):
        if (self.type == "json_schema") != (self.json_schema is not None):
            raise ValueError("只有 json_schema 模式必须提供结构定义")
        return self


class ModelRequest(Contract):
    context: CallContext
    messages: list[Message] = Field(min_length=1)
    model: Label = "agent-default"
    stream: bool = False
    generation: GenerationConfig = Field(default_factory=GenerationConfig)
    metadata: dict[str, str] = Field(default_factory=dict)
    response_format: ResponseFormat = Field(default_factory=ResponseFormat)
    prompt_name: Label | None = None
    prompt_version: Label | None = None

    @model_validator(mode="after")
    def pinned(self):
        if (self.prompt_name is None) != (self.prompt_version is None):
            raise ValueError("进入调用层之前必须选定模板版本")
        return self
