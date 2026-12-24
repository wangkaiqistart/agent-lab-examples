"""把模型选择和程序执行分开。ask 是可替换的离线模型接口，未发送网络请求。"""

import asyncio

from order_schemas import ToolCall
from tool_batch import batch, execute_bound
from tool_runtime import ExecutionContext, ToolDefinition, ToolRuntime


def model_request(messages, tools):
    """只展示工具选择相关字段。无可见工具时省略工具选项，仍能请求文字回答。"""
    request = {"messages": messages}
    if tools:
        request["tools"] = tools
        request["tool_choice"] = "auto"
    return request


def read_calls(reply, seen):
    """先检查同一批调用的编号，再启动任何处理器。参数内容仍由 Runtime 校验。"""
    if reply.get("role") != "assistant":
        raise ValueError("只接受助手的调用提议")
    items = reply.get("tool_calls")
    if items is None:
        return []
    if not isinstance(items, list):
        raise ValueError("工具调用必须是列表")
    calls = []
    for item in items:
        if not isinstance(item, dict) or item.get("type") != "function":
            raise ValueError("只支持函数调用")
        fn = item.get("function")
        if not isinstance(fn, dict):
            raise ValueError("缺少函数定义")
        call = ToolCall(
            id=item.get("id"), name=fn.get("name"), arguments_json=fn.get("arguments")
        )
        if call.id in seen:
            raise ValueError("重复调用编号")
        seen.add(call.id)
        calls.append(call)
    return calls


async def chat(ask, runtime, ctx, question, limit=4, *, parallel=False):
    """limit 限制请求模型的轮数。一次提议可以有多条调用，每条又有独立的重试预算。"""
    messages = [{"role": "user", "content": question}]
    seen = set()
    for _ in range(limit):
        reply = await ask(messages.copy(), runtime.model_tools(ctx))
        calls = read_calls(reply, seen)
        # 保留完整的助手消息。只追加一串 tool 结果会丢失它们对应的提议。
        messages.append(reply)
        if not calls:
            return messages
        if parallel:
            # 仅当调用方已确认查询独立时开启。先收齐结果，再进入下一轮。
            results = await batch(runtime, calls, ctx)
            messages.extend(results.values())
        else:
            for call in calls:
                _, result = await execute_bound(runtime, call, ctx)
                messages.append(result)
    raise RuntimeError("本轮到达上限")


async def scripted(messages, tools):
    """固定回复只用于检查消息回填，不根据问句猜测业务条件。"""
    if messages[-1]["role"] == "tool":
        return {"role": "assistant", "content": messages[-1]["content"]}
    if not tools:
        return {"role": "assistant", "content": "当前没有可用的订单查询工具，无法核实订单。"}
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
