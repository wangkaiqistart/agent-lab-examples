"""受限的工具对话。ask 返回一条已解析的 assistant 消息，运行时负责参数与回填。"""

import asyncio

from order_schemas import ToolCall
from tool_runtime import ExecutionContext, ToolDefinition, ToolRuntime


async def chat(ask, runtime, ctx, question, limit=4):
    messages = [{"role": "user", "content": question}]
    seen = set()
    for _ in range(limit):
        reply = await ask(messages.copy(), runtime.model_tools(ctx))
        messages.append(reply)
        calls = reply.get("tool_calls", [])
        if not calls:
            return messages
        for item in calls:
            fn = item["function"]
            call = ToolCall(id=item["id"], name=fn["name"], arguments_json=fn["arguments"])
            if call.id in seen:
                raise ValueError("重复调用编号")
            seen.add(call.id)
            messages.append(await runtime.execute(call, ctx))
    raise RuntimeError("本轮到达上限")


async def scripted(messages, tools):
    if messages[-1]["role"] == "tool":
        return {"role": "assistant", "content": messages[-1]["content"]}
    name = tools[0]["function"]["name"]
    return {
        "role": "assistant",
        "tool_calls": [
            {
                "id": "call_A",
                "type": "function",
                "function": {"name": name, "arguments": '{"status":"pending"}'},
            }
        ],
    }


if __name__ == "__main__":
    user = ExecutionContext("u7", frozenset({"order:read"}))
    result = asyncio.run(chat(scripted, ToolRuntime(ToolDefinition()), user, "待处理订单"))
    print(result[-1]["content"])
