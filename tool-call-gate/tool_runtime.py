"""可注入异步处理器的调用门禁。顺序是契约的一部分，尤其是发生拒绝时。"""

import asyncio
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from order_schemas import Results, SearchOrdersInput, ToolCall, ToolError
from pydantic import ValidationError


@dataclass(frozen=True)
class ExecutionContext:
    user_id: str
    permissions: frozenset[str]
    approved: frozenset[tuple[str, str, str, str]] = frozenset()


def approval_key(user_id, call):
    """审批绑定用户、编号、工具和原始参数。改变任何字段都需要重新核对。
    这里演示只读工具的静态准入。一次性票据与有效期见退款示例。
    """
    return user_id, call.id, call.name, call.arguments_json


async def search_orders(args, ctx):
    # 先限制属主再执行过滤和分页，不能先查全量结果再让模型筛选。
    rows = [
        ("u7", "A", "pending", 1200),
        ("u8", "B", "pending", 8900),
        ("u7", "C", "paid", 500),
    ]
    created = date(2026, 8, 1)
    return {
        "orders": [
            dict(order_id=key, status=status, amount_cents=value, created_at=created)
            for owner, key, status, value in rows
            if owner == ctx.user_id
            and (not args.status or status == args.status)
            and (not args.created_from or created >= args.created_from)
        ][: args.limit]
    }


@dataclass(frozen=True)
class ToolDefinition:
    handler: Callable = search_orders
    name: str = "search_orders"
    description: str = "查询当前用户订单，请提供状态或起始日期。只读，不取消或退款。"
    permission: str = "order:read"
    risk: str = "low"
    input_model: type = SearchOrdersInput
    output_model: type = Results
    error_model: type = ToolError
    timeout_seconds: float = 5
    max_retries: int = 2
    idempotent: bool = True

    def __post_init__(self):
        if (
            type(self.max_retries) is not int
            or self.max_retries < 0
            or type(self.idempotent) is not bool
            or self.timeout_seconds <= 0
            or self.risk not in {"low", "high"}
        ):
            raise ValueError("配置不合法")

    def to_model_tool(self):
        """提供给模型的工具只有名称、说明和输入约定，身份、风险与处理器都留在 Runtime。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.input_model.model_json_schema(),
            },
        }


class TransientToolError(Exception):
    """由适配层明确标记为瞬时的故障。"""


class ToolRuntime:
    def __init__(self, tool, backoff=0.01):
        self.tool = tool
        self.backoff = backoff
        self.trace = []

    def model_tools(self, ctx):
        return [self.tool.to_model_tool()] if self.tool.permission in ctx.permissions else []

    async def execute(self, call, ctx):
        """业务函数只在全部前置条件满足后执行。
        只读且幂等的瞬时故障可以消耗重试预算。
        输出错误不进入修复循环。"""
        spec = self.tool
        attempt = 0

        def finish(code=None, description="", retryable=False, result=None):
            # 不记录原始入参，拒绝路径和执行路径都只留一条最终记录。
            self.trace.append({"id": call.id, "attempt": attempt, "code": code or "OK"})
            if code:
                error = spec.error_model(code=code, message=description, retryable=retryable)
                result = json.dumps({"error": error.model_dump()}, ensure_ascii=False)
            return {"role": "tool", "tool_call_id": call.id, "content": result}

        if call.name != spec.name:
            return finish("TOOL_NOT_FOUND")
        try:
            args = spec.input_model.model_validate_json(call.arguments_json)
        except ValidationError as exc:
            details = [
                {"path": ".".join(map(str, i["loc"])), "message": i["msg"]}
                for i in exc.errors()
            ]
            return finish("INVALID_ARGUMENT", json.dumps(details, ensure_ascii=False))
        if spec.permission not in ctx.permissions:
            return finish("PERMISSION_DENIED")
        if spec.risk == "high" and approval_key(ctx.user_id, call) not in ctx.approved:
            return finish("APPROVAL_REQUIRED")

        while True:
            attempt += 1
            try:
                async with asyncio.timeout(spec.timeout_seconds):
                    raw = await spec.handler(args, ctx)
            except TimeoutError:
                code = "TIMEOUT"
            except TransientToolError:
                code = "UPSTREAM_ERROR"
            except Exception:
                # 未分类错误不重试，也不把内部异常或凭据发给模型。
                return finish("UPSTREAM_ERROR", "内部错误")
            else:
                try:
                    result = spec.output_model.model_validate(raw)
                except ValidationError:
                    return finish("INVALID_OUTPUT", "处理器输出不符合约定")
                return finish(result=result.model_dump_json())
            # 已发生过一次尝试。重试次数不包括首发，写入类工具必须显式声明幂等性。
            can_retry = spec.idempotent and spec.risk == "low"
            if not can_retry or attempt > spec.max_retries:
                return finish(code, "调用暂不可用", can_retry)
            await asyncio.sleep(self.backoff * 2 ** (attempt - 1))


async def demo():
    runtime = ToolRuntime(ToolDefinition())
    ctx = ExecutionContext("u7", frozenset({"order:read"}))
    for raw in ["{}", '{"status":"pending","user_id":"u8"}', '{"status":"pending"}']:
        call = ToolCall(
            id=f"call_{len(runtime.trace)}", name="search_orders", arguments_json=raw
        )
        row = await runtime.execute(call, ctx)
        print(
            row["tool_call_id"],
            runtime.trace[-1]["code"],
            "处理次数",
            runtime.trace[-1]["attempt"],
        )
        if runtime.trace[-1]["code"] == "OK":
            print(row["content"])


if __name__ == "__main__":
    asyncio.run(demo())
