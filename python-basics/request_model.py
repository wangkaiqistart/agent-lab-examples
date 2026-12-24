"""先限制单条消息，再用模型级校验确认整组请求是否能开始新一轮对话。"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=500)


class Request(BaseModel):
    messages: list[Line] = Field(min_length=1)
    tag: str | None = None

    @model_validator(mode="after")
    def check_turn(self):
        """消息列表先保证非空。
        通过字段检查后，模型级校验还要求末条必须是新问题。"""
        if self.messages[-1].role != "user":
            raise ValueError("需要一个新问题")
        return self


def validate(role, text):
    return Request.model_validate({"messages": [{"role": role, "content": text}]})


assert validate("user", "  内容 ").messages[0].content == "内容"
try:
    validate("assistant", "知道了")
except ValidationError as exc:
    assert "需要一个新问题" in str(exc)
else:
    raise AssertionError("错误顺序被放行")
