"""用真实 MCP 会话检查订单。联网调用需要同时配置开关和密钥。"""
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import NamedTuple

import jsonschema
from mcp import Client, StdioServerParameters, stdio_client
from openai import AsyncOpenAI
from strict_json import load_action


class ToolCall(NamedTuple):
    """模型对话中的一次动作。"""

    id: str
    name: str
    arguments: dict


class ModelReply(NamedTuple):
    """最终文本和请求互斥，由适配器检查。"""

    text: str | None = None
    tool_call: ToolCall | None = None


class Route(NamedTuple):
    """服务内的原名与本轮输入协议。"""

    remote: str
    schema: dict
    description: str


async def discover_tools(client, service):
    routes = {}
    for item in (await client.list_tools()).tools:
        name = f"{service}.{item.name}"
        if name in routes:
            raise RuntimeError("DUPLICATE_TOOL")
        schema = dict(item.input_schema, additionalProperties=False)
        routes[name] = Route(item.name, schema, item.description or "")
    return routes


def result_payload(response, limit=2000):
    if response.is_error:
        # 只向模型传递约定的业务原因。服务异常详情可能包含内部信息。
        text = getattr(response.content[0], "text", "") if response.content else ""
        known = ("ORDER_NOT_FOUND", "INVALID_REASON")
        # 此 SDK 将 ToolError 封装为「Error executing tool 名称: 业务码」。
        code = text.rsplit(": ", 1)[-1].strip()
        reason = code if code in known else "UNKNOWN"
        return {"ok": False, "code": "MCP_TOOL_ERROR", "reason": reason}
    record = response.structured_content
    if not isinstance(record, dict):
        return {"ok": False, "code": "INVALID_OUTPUT"}
    if len(json.dumps(record, ensure_ascii=False)) > limit:
        return {"ok": False, "code": "RESULT_TOO_LARGE"}
    return record


class ToolRuntime:
    def __init__(self, client):
        self.client = client
        self.sent = 0

    async def execute(self, call, routes):
        route = routes.get(call.name)
        if route is None:
            return {"ok": False, "code": "TOOL_NOT_FOUND"}
        try:
            jsonschema.validate(call.arguments, route.schema)
        except jsonschema.ValidationError:
            return {"ok": False, "code": "INVALID_ARGUMENT"}
        # 计数就在发送点。连接异常向上抛，不能伪装成订单不存在。
        self.sent += 1
        response = await self.client.call_tool(route.remote, call.arguments)
        return result_payload(response)


def parse_reply(response):
    if not isinstance(getattr(response, "choices", None), list) or len(response.choices) != 1:
        raise RuntimeError("EXPECTED_ONE_REPLY")
    choice = response.choices[0]
    msg = getattr(choice, "message", None)
    if msg is None or getattr(msg, "refusal", None):
        raise RuntimeError("MODEL_REFUSAL")
    if getattr(msg, "function_call", None) is not None:
        raise RuntimeError("UNSUPPORTED_CALL")

    calls = getattr(msg, "tool_calls", None)
    if calls is None:
        calls = []
    if not isinstance(calls, list):
        raise RuntimeError("INVALID_CALL_LIST")
    reason = getattr(choice, "finish_reason", None)
    if reason == "stop" and not calls:
        if isinstance(getattr(msg, "content", None), str) and msg.content.strip():
            return ModelReply(text=msg.content)
        raise RuntimeError("EMPTY_REPLY")

    # 残片即使能解析成 JSON，也要先确认模型完整输出了调用。
    if reason != "tool_calls" or len(calls) != 1:
        raise RuntimeError("INCOMPLETE_OR_AMBIGUOUS_CALL")
    raw = calls[0]
    if getattr(raw, "type", "function") != "function":
        raise RuntimeError("UNSUPPORTED_CALL")
    fn = getattr(raw, "function", None)
    cid = getattr(raw, "id", None)
    name = getattr(fn, "name", None)
    if not all(isinstance(s, str) and s.strip() for s in (cid, name)):
        raise RuntimeError("MISSING_ID_OR_NAME")
    try:
        args = load_action(getattr(fn, "arguments", None))
    except (ValueError, TypeError) as exc:
        raise RuntimeError("INVALID_TOOL_ARGUMENTS") from exc
    if type(args) is not dict:
        raise RuntimeError("EXPECTED_OBJECT")
    return ModelReply(tool_call=ToolCall(cid, name, args))


class DeepSeekProvider:
    def __init__(self):
        self.client = AsyncOpenAI(
            base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com"),
            api_key=os.environ["DEEPSEEK_API_KEY"],
        )
        self.model = os.environ["LLM_MODEL"]

    async def complete(self, messages, specs):
        result = await self.client.chat.completions.create(
            messages=messages, tools=specs, model=self.model, tool_choice="auto"
        )
        return parse_reply(result)


def function(name, **values):
    return {"type": "function", "function": {"name": name, **values}}


async def run_agent(provider, runtime, tools, user_input, max_rounds=4):
    history = [{"role": "user", "content": user_input}]
    # 模型侧使用下划线，内部保留服务限定名，发给 Server 的是原名。
    aliases = {key.replace(".", "__"): key for key in tools}
    if len(aliases) != len(tools):
        raise RuntimeError("AMBIGUOUS_ALIAS")
    specs = [
        function(key, description=tools[name].description, parameters=tools[name].schema)
        for key, name in aliases.items()
    ]
    seen = set()
    for _ in range(max_rounds):
        reply = await provider.complete(list(history), specs)
        if reply.tool_call is None:
            if isinstance(reply.text, str) and reply.text.strip():
                return reply.text
            raise RuntimeError("MISSING_ANSWER")
        call = reply.tool_call
        if not all(isinstance(x, str) and x.strip() for x in (call.id, call.name)):
            raise RuntimeError("MISSING_ID_OR_NAME")
        if type(call.arguments) is not dict:
            raise RuntimeError("EXPECTED_OBJECT")
        if reply.text is not None or call.id in seen:
            raise RuntimeError("AMBIGUOUS_REPLY")
        seen.add(call.id)

        # 保存模型原名和原编号，只有执行时才换成内部名称。
        item = function(call.name, arguments=json.dumps(call.arguments, ensure_ascii=False))
        item["id"] = call.id
        history.append({"role": "assistant", "content": None, "tool_calls": [item]})
        target = aliases.get(call.name)
        if target is None:
            # 内部名称也不能绕过本轮向模型公布的别名清单。
            data = {"ok": False, "code": "TOOL_NOT_FOUND"}
        else:
            data = await runtime.execute(ToolCall(call.id, target, call.arguments), tools)
        history.append({"role": "tool", "tool_call_id": call.id,
                        "content": json.dumps(data, ensure_ascii=False)})
    raise RuntimeError("MAX_ROUNDS_EXCEEDED")


async def check_session(client):
    routes = await discover_tools(client, "orders")
    resources = await client.list_resources()
    prompts = await client.list_prompts()
    print("PROTOCOL", client.protocol_version)
    print("TOOLS", sorted(routes))
    print("RESOURCES", [str(row.uri) for row in resources.resources])
    print("PROMPTS", [row.name for row in prompts.prompts])
    guide = await client.read_resource("policy://order-status")
    job = await client.get_prompt("order_assistant", {"order_id": "ord_1001"})
    assert "已发货" in guide.contents[0].text
    assert "ord_1001" in job.messages[0].content.text

    runtime = ToolRuntime(client)
    async def lookup(cid, **args):
        return await runtime.execute(ToolCall(cid, "orders.get_order", args), routes)

    first = await lookup("a", order_id="ord_1001")
    assert first["status"] == "shipped" and runtime.sent == 1
    print("CONTRACT SUCCESS", first["status"])
    second = await lookup("b")
    assert second["code"] == "INVALID_ARGUMENT" and runtime.sent == 1
    print("REJECT", second["code"])
    third = await lookup("c", order_id="ord_missing")
    assert third["code"] == "MCP_TOOL_ERROR" and third["reason"] == "ORDER_NOT_FOUND"
    assert runtime.sent == 2
    print("FAIL", third["code"], third["reason"])
    return routes, runtime


async def main():
    path = Path(__file__).with_name("server.py").resolve()
    child = StdioServerParameters(command=sys.executable, args=[str(path)])
    async with Client(stdio_client(child)) as session:
        routes, runtime = await check_session(session)
        if os.environ.get("USE_LIVE_MODEL") == "1":
            # 查询只给读权限，售后动作不进入本轮清单。
            allowed = {"orders.get_order": routes["orders.get_order"]}
            task = "查 ord_missing。若订单不存在，再查 ord_1002 并报告状态。"
            print("LIVE", await run_agent(DeepSeekProvider(), runtime, allowed, task))
        else:
            print("LIVE SKIP")


if __name__ == "__main__":
    asyncio.run(main())
