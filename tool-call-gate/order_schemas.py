"""模型提交条件，宿主掌握身份。输入和输出不能共享一个宽松字典。"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


Status = Literal["pending", "paid", "shipped", "cancelled"]


class SearchOrdersInput(StrictModel):
    status: Status | None = None
    created_from: date | None = None
    limit: int = Field(default=10, ge=1, le=50)

    @model_validator(mode="after")
    def require_filter(self):
        # JSON Schema 中单独看两个字段都可以为 null，组合必须在这里核对。
        if self.status is None and self.created_from is None:
            raise ValueError("status 与 created_from 至少提供一个")
        return self


class OrderSummary(StrictModel):
    order_id: str
    status: Status
    created_at: date
    amount_cents: int = Field(ge=0)


class Results(StrictModel):
    orders: list[OrderSummary]


class ToolError(StrictModel):
    code: str
    message: str
    retryable: bool


class ToolCall(StrictModel):
    id: str = Field(min_length=1)
    name: str
    arguments_json: str
