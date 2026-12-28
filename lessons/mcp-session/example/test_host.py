"""用合成模型回执核对分派顺序，不请求在线模型或远程业务服务。"""

import json
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

from host import DeepSeekProvider, ModelReply, Route, ToolCall, ToolRuntime, result_payload, run_agent


def reply(finish="stop", *, calls=None, text=None, refusal=None, legacy=None):
    message = NS(tool_calls=calls, content=text, refusal=refusal, function_call=legacy)
    return NS(choices=[NS(finish_reason=finish, message=message)])


def call(arguments='{"order_id":"ord_1001"}'):
    return NS(id="c7", function=NS(name="orders__get_order", arguments=arguments))


def provider(*responses):
    # 只替换 SDK 的传输入口，保留真实的回执解析与消息组装。
    model = DeepSeekProvider.__new__(DeepSeekProvider)
    model.model = "local"
    model.client = NS(chat=NS(completions=NS(create=AsyncMock(side_effect=responses))))
    return model


class HostTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.orders = {"orders.get_order": Route("get_order", {"type": "object"}, "查单")}

    async def test_only_advertised_alias_can_be_dispatched(self):
        for name in ("orders.get_order", "get_order", "orders_get_order", "orders__create_ticket"):
            with self.subTest(name=name):
                proposal = call()
                proposal.function.name = name
                model = provider(reply("tool_calls", calls=[proposal]), reply(text="无法查询"))
                runtime = ToolRuntime(AsyncMock())
                await run_agent(model, runtime, self.orders, "查单")
                runtime.client.call_tool.assert_not_awaited()
                self.assertEqual(runtime.sent, 0)
                request = model.client.chat.completions.create.await_args.kwargs
                self.assertEqual([t["function"]["name"] for t in request["tools"]], ["orders__get_order"])
                last = request["messages"][-1]
                self.assertEqual(last["tool_call_id"], "c7")
                self.assertEqual(json.loads(last["content"])["code"], "TOOL_NOT_FOUND")

    async def test_incomplete_call_never_reaches_runtime(self):
        for raw in [
            reply("length", calls=[call()]),
            reply(calls=[call()]),
            reply("tool_calls", calls=[call()], refusal="拒绝"),
            reply(text="已经发货", legacy=call().function),
            reply("tool_calls", calls=[call()], legacy=call().function),
            reply("tool_calls", calls=[call('{"order_id":"A","order_id":"B"}')]),
            reply("tool_calls", calls=[call('{"amount":1e500}')]),
            reply("tool_calls", calls=[call(), call()]),
            reply("tool_calls", calls=[call("[]")]),
            reply("tool_calls", calls=[call("{")]),
            reply("tool_calls", calls=[]),
            reply(text="  "),
            NS(choices=[]),
        ]:
            with self.subTest(raw=raw):
                runtime = AsyncMock()
                with self.assertRaises(RuntimeError):
                    await run_agent(provider(raw), runtime, {}, "查单")
                runtime.execute.assert_not_awaited()

    async def test_empty_text_from_another_adapter_is_not_final(self):
        model = AsyncMock()
        model.complete.return_value = ModelReply(text=" ")
        with self.assertRaises(RuntimeError):
            await run_agent(model, AsyncMock(), {}, "查单")

    async def test_assistant_call_and_result_travel_together(self):
        model = provider(reply("tool_calls", calls=[call()]), reply(text="已发货"))
        runtime = AsyncMock()
        runtime.execute.return_value = {"status": "shipped"}
        self.assertEqual(await run_agent(model, runtime, self.orders, "查单"), "已发货")
        runtime.execute.assert_awaited_once_with(
            ToolCall("c7", "orders.get_order", {"order_id": "ord_1001"}), self.orders
        )
        messages = model.client.chat.completions.create.await_args.kwargs["messages"]
        self.assertEqual([m["role"] for m in messages], ["user", "assistant", "tool"])
        self.assertEqual(messages[1]["tool_calls"][0]["id"], messages[2]["tool_call_id"])
        self.assertEqual(json.loads(messages[2]["content"])["status"], "shipped")

    async def test_only_pass_remote_name_and_known_fields(self):
        session = AsyncMock()
        session.call_tool.return_value = NS(is_error=False, structured_content={"status": "pending"})
        runtime = ToolRuntime(session)
        route = Route("get_order", {
            "type": "object", "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"], "additionalProperties": False
        }, "查单")
        routes = {"orders.get_order": route}
        for args in [{}, {"order_id": "x", "admin": True}]:
            reply1 = await runtime.execute(ToolCall("c", "orders.get_order", args), routes)
            self.assertEqual(reply1["code"], "INVALID_ARGUMENT")
        session.call_tool.assert_not_called()
        remote = call()
        model = provider(reply("tool_calls", calls=[remote]), reply(text="待处理"))
        self.assertEqual("待处理", await run_agent(model, runtime, routes, "查单"))
        session.call_tool.assert_awaited_once_with("get_order", {"order_id": "ord_1001"})
        self.assertEqual(runtime.sent, 1)

    async def test_duplicate_id_rejected_and_rounds_bounded(self):
        step = reply("tool_calls", calls=[call()])
        runtime = AsyncMock()
        runtime.execute.return_value = {"status": "shipped"}
        with self.assertRaisesRegex(RuntimeError, "AMBIGUOUS_REPLY"):
            await run_agent(provider(step, step), runtime, self.orders, "查单")
        runtime.execute.assert_awaited_once()
        with self.assertRaisesRegex(RuntimeError, "MAX_ROUNDS_EXCEEDED"):
            await run_agent(provider(step), runtime, self.orders, "查单", max_rounds=1)

    def test_result_is_structured_and_bounded(self):
        for data, code in [(None, "INVALID_OUTPUT"), ({"message": "a" * 2001}, "RESULT_TOO_LARGE")]:
            self.assertEqual(result_payload(NS(is_error=False, structured_content=data))["code"], code)
        unknown = NS(is_error=True, content=[NS(text="服务异常详情")])
        self.assertEqual(result_payload(unknown)["reason"], "UNKNOWN")
