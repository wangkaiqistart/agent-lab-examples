"""两次同名调用，第二次先完成。运行 python lookup_pair.py 可重建 order_pair.json。

这是一次独立的状态查询。模拟模型只负责提议和读回结果，实际使用 chat 和 ToolRuntime。
通过事件控制先后，用异常模拟一次上游超时。没有发起网络查询，也没有写入订单。
"""

import asyncio
import json
from typing import Literal

from conversation import chat
from order_schemas import StrictModel
from tool_runtime import ExecutionContext, ToolDefinition, ToolRuntime


class LookupInput(StrictModel):
    # 这个小型服务只接受两笔已知的演示订单，查询者身份另从会话取得。
    order_id: Literal["ord_123", "ord_456"]


class LookupOutput(StrictModel):
    order_id: str
    status: Literal["paid", "unpaid"]


def propose_lookup(call_id, order_id):
    """一次模型调用可以产生两个函数调用。相同的函数名不能代替每次调用自己的编号。"""
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": "get_order",
            "arguments": json.dumps({"order_id": order_id}, separators=(",", ":")),
        },
    }


def summarize(messages):
    """模拟下一轮读取消息。按原始提议的顺序组织答案，用编号查观察，不按位置配对。"""
    results = {
        m["tool_call_id"]: json.loads(m["content"]) for m in messages if m["role"] == "tool"
    }
    lines = []
    for call in messages[1]["tool_calls"]:
        order_id = json.loads(call["function"]["arguments"])["order_id"]
        observed = results[call["id"]]
        if "error" in observed:
            lines.append(f"{order_id} 查询失败（{observed['error']['code']}），状态未核实")
        else:
            # 调用编号正确也不保证上游一定返回了正确的业务对象。
            if observed["order_id"] != order_id:
                raise ValueError("订单号与请求不符")
            status = "已付款" if observed["status"] == "paid" else "未付款"
            lines.append(f"{order_id} {status}")
    return "。".join(lines) + "。"


async def lookup_pair():
    """两个查询相互独立。为观察部分成功，本次关闭额外重试。"""
    second_ready = asyncio.Event()

    async def get_order(args, ctx):
        if ctx.user_id != "u7":
            raise ValueError("不在样本范围")
        if args.order_id == "ord_123":
            # 让第二次查询先返回，避免靠 sleep 猜测机器的执行速度。
            await second_ready.wait()
            raise TimeoutError()
        second_ready.set()
        return {"order_id": args.order_id, "status": "paid"}

    spec = ToolDefinition(
        name="get_order",
        description="只读查询当前用户名下指定订单的支付状态。",
        input_model=LookupInput,
        output_model=LookupOutput,
        handler=get_order,
        max_retries=0,
    )
    runtime = ToolRuntime(spec)
    user = ExecutionContext("u7", frozenset({"order:read"}))

    async def ask(messages, tools):
        if messages[-1]["role"] == "user":
            return {
                "role": "assistant",
                "tool_calls": [
                    propose_lookup("call_A", "ord_123"),
                    propose_lookup("call_B", "ord_456"),
                ],
            }
        return {"role": "assistant", "content": summarize(messages)}

    return await chat(ask, runtime, user, "查一下 ord_123 和 ord_456 的状态", parallel=True)


if __name__ == "__main__":
    history = asyncio.run(lookup_pair())
    # 只导出这次工具往返。首尾的用户问题与模拟回答由测试另行核对。
    print(json.dumps(history[1:-1], ensure_ascii=False, indent=2))
