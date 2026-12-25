"""只查昨天创建、仍未付款的订单。运行 python day_orders.py，使用固定业务日和合成数据。

基础版 search_orders 只约定了起始日，pending 也没有说明支付状态。这里为另一个
独立的 Runtime 装配有起止日期和明确支付状态的查询契约。两份定义不会同时发给模型。
"""

import asyncio
import json
from datetime import date, timedelta
from typing import Literal

from order_schemas import StrictModel, ToolCall, ToolError
from pydantic import Field, model_validator
from tool_runtime import ExecutionContext, ToolDefinition, ToolRuntime

PaymentStatus = Literal["unpaid", "paid", "cancelled"]


class DateRangeInput(StrictModel):
    """以订单系统的业务日为单位，两端都包含。起止日期相同就只查这一天。"""

    created_from: date
    created_to: date
    status: PaymentStatus
    limit: int = Field(default=20, ge=1, le=100)

    @model_validator(mode="after")
    def check_range(self):
        if self.created_to < self.created_from:
            raise ValueError("结束日不能早于起始日")
        return self


class Order(StrictModel):
    order_id: str
    status: PaymentStatus
    created_at: date
    amount_cents: int = Field(ge=0)


class SearchOrdersOutput(StrictModel):
    orders: list[Order]
    total: int = Field(ge=0)


# owner 只在服务内部使用。特意放入今天的订单、昨天已支付的订单和其他人的订单。
ROWS = (
    ("u7", "ord_123", "unpaid", date(2026, 12, 2), 1250),
    ("u7", "ord_456", "unpaid", date(2026, 12, 2), 980),
    ("u7", "ord_457", "unpaid", date(2026, 12, 3), 3200),
    ("u7", "ord_458", "paid", date(2026, 12, 2), 830),
    ("u8", "ord_459", "unpaid", date(2026, 12, 2), 2600),
    ("u7", "ord_460", "unpaid", date(2026, 12, 1), 720),
)


async def filter_orders(args, ctx):
    """先按可信身份和查询条件筛选，再计数、截取结果，避免泄露其他人的订单总数。"""
    matches = [
        dict(order_id=key, status=status, created_at=day, amount_cents=cents)
        for owner, key, status, day, cents in ROWS
        if owner == ctx.user_id
        and status == args.status
        and args.created_from <= day <= args.created_to
    ]
    return {"orders": matches[: args.limit], "total": len(matches)}


# 处理器只负责查数据。模型得到这份定义的公开部分，权限检查由 Runtime 执行。
SEARCH_ORDERS = ToolDefinition(
    name="search_orders",
    description="按创建日期区间和支付状态查询当前用户的订单。含首尾两日，只读，不能取消或退款。",
    input_model=DateRangeInput,
    output_model=SearchOrdersOutput,
    error_model=ToolError,
    permission="order:read",
    risk="low",
    handler=filter_orders,
)


def yesterday_call(today):
    """模拟意图已解析的模型提议。业务日期由应用明确提供，避免随运行机器的时区变化。"""
    day = (today - timedelta(days=1)).isoformat()
    args = {"status": "unpaid", "created_from": day, "created_to": day}
    return ToolCall(id="call_A", name=SEARCH_ORDERS.name, arguments_json=json.dumps(args))


if __name__ == "__main__":
    runtime = ToolRuntime(SEARCH_ORDERS)
    user = ExecutionContext("u7", frozenset({"order:read"}))
    call = yesterday_call(date(2026, 12, 3))
    result = asyncio.run(runtime.execute(call, user))
    print(call.arguments_json)
    print(result["tool_call_id"], result["content"])
