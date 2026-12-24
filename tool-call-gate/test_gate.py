import asyncio
import json
import unittest
from unittest.mock import AsyncMock

from minimal_tool_loop import roundtrip
from tool_batch import batch
from tool_runtime import (
    ExecutionContext,
    ToolCall,
    ToolDefinition,
    ToolRuntime,
    TransientToolError,
    approval_key,
    search_orders,
)

CTX = ExecutionContext("u7", frozenset({"order:read"}))
CALL = ToolCall(id="A", name="search_orders", arguments_json='{"status":"pending"}')


class GateTests(unittest.IsolatedAsyncioTestCase):
    def runtime(self, **changes):
        self.handler = changes.pop("handler", AsyncMock(side_effect=search_orders))
        return ToolRuntime(ToolDefinition(handler=self.handler, **changes), backoff=0)

    async def test_roundtrip(self):
        rt = self.runtime()
        rows = await roundtrip(rt, CALL, CTX, "查订单")
        self.assertEqual([r["role"] for r in rows], ["system", "user", "assistant", "tool"])
        self.assertEqual(set(rows[-1]), {"role", "tool_call_id", "content"})
        orders = json.loads(rows[-1]["content"])["orders"]
        self.assertEqual([r["order_id"] for r in orders], ["A"])
        self.assertNotIn("user_id", orders[0])

    async def test_forbidden(self):
        rt = self.runtime()
        ctx = ExecutionContext("u7", frozenset())
        self.assertFalse(rt.model_tools(ctx))
        await rt.execute(CALL, ctx)
        self.assertEqual(rt.trace[-1]["code"], "PERMISSION_DENIED")
        self.handler.assert_not_called()

    async def test_input(self):
        rt = self.runtime()
        for raw in [
            "{}",
            '{"status":"paid","limit":"10"}',
            '{"status":"paid","user_id":"u8"}',
            '{"approved":true}',
            "{",
        ]:
            r = await rt.execute(CALL.model_copy(update={"arguments_json": raw}), CTX)
            self.assertEqual(json.loads(r["content"])["error"]["code"], "INVALID_ARGUMENT")
            self.assertEqual(r["tool_call_id"], CALL.id)
        self.handler.assert_not_called()

    async def test_unknown(self):
        rt = self.runtime()
        await rt.execute(CALL.model_copy(update={"name": "write"}), CTX)
        self.assertEqual(rt.trace[-1]["code"], "TOOL_NOT_FOUND")
        self.handler.assert_not_called()

    async def test_approval(self):
        rt = self.runtime(risk="high")
        await rt.execute(CALL, CTX)
        self.assertEqual(rt.trace[-1]["code"], "APPROVAL_REQUIRED")
        self.handler.assert_not_called()
        approved = ExecutionContext(
            "u7", CTX.permissions, frozenset({approval_key("u7", CALL)})
        )
        changed = CALL.model_copy(update={"arguments_json": '{"status":"paid"}'})
        await rt.execute(changed, approved)
        self.assertEqual(rt.trace[-1]["code"], "APPROVAL_REQUIRED")
        self.handler.assert_not_called()
        await rt.execute(CALL, approved)
        self.handler.assert_awaited_once()

    async def test_bad_output(self):
        """返回值多带了用户标识，应该算调用前拒绝吗？

        让处理器在空订单列表之外返回 user_id。
        检查处理器确实执行过一次，末条轨迹记录 INVALID_OUTPUT。
        输出被拒收时，调用本身已经发生。
        """
        rt = self.runtime(handler=AsyncMock(return_value={"orders": [], "user_id": "u7"}))
        await rt.execute(CALL, CTX)
        self.handler.assert_awaited_once()
        self.assertEqual(rt.trace[-1]["code"], "INVALID_OUTPUT")

    async def test_retry(self):
        rt = self.runtime(
            handler=AsyncMock(
                side_effect=[TransientToolError(), TransientToolError(), {"orders": []}]
            )
        )
        await rt.execute(CALL, CTX)
        self.assertEqual(rt.trace, [{"id": "A", "attempt": 3, "code": "OK"}])

    async def test_timeout(self):
        async def slow(*args):
            await asyncio.Event().wait()

        for idem, n in [(True, 2), (False, 1)]:
            rt = self.runtime(
                handler=slow, idempotent=idem, max_retries=1, timeout_seconds=0.005
            )
            r = await rt.execute(CALL, CTX)
            self.assertEqual(rt.trace[-1]["attempt"], n)
            self.assertEqual(json.loads(r["content"])["error"]["retryable"], idem)

    async def test_reverse_batch(self):
        ready = asyncio.Event()

        async def handler(args, ctx):
            if args.status == "pending":
                await ready.wait()
            else:
                ready.set()
            return await search_orders(args, ctx)

        rt = self.runtime(handler=handler)
        other = ToolCall(id="B", name=CALL.name, arguments_json='{"status":"paid"}')
        result = await batch(rt, [CALL, other], CTX)
        self.assertEqual([row["id"] for row in rt.trace], ["B", "A"])
        self.assertEqual(result["A"]["tool_call_id"], "A")
        self.assertEqual(json.loads(result["B"]["content"])["orders"][0]["status"], "paid")

    async def test_duplicate_id(self):
        rt = self.runtime()
        with self.assertRaises(ValueError):
            await batch(rt, [CALL, CALL], CTX)
        self.handler.assert_not_called()

    async def test_error_not_leaked(self):
        rt = self.runtime(handler=AsyncMock(side_effect=RuntimeError("内部调试字段")))
        r = await rt.execute(CALL, CTX)
        self.assertNotIn("内部调试字段", r["content"])
        self.handler.assert_awaited_once()


class DialogueTests(unittest.IsolatedAsyncioTestCase):
    async def test_assistant_receives_bound_result(self):
        from conversation import chat, scripted

        runtime = ToolRuntime(ToolDefinition())
        rows = await chat(scripted, runtime, CTX, "待处理订单")
        self.assertEqual([m["role"] for m in rows], ["user", "assistant", "tool", "assistant"])
        self.assertEqual(rows[1]["tool_calls"][0]["id"], rows[2]["tool_call_id"])
        self.assertEqual(rows[3]["content"], rows[2]["content"])
        self.assertEqual(len(runtime.trace), 1)

    async def test_exported_examples_match_runtime(self):
        from pathlib import Path

        folder = Path(__file__).parent

        def read(name):
            return json.loads((folder / name).read_text(encoding="utf-8"))

        rt = ToolRuntime(ToolDefinition())
        self.assertEqual(rt.tool.to_model_tool(), read("definition.json"))
        error = await rt.execute(
            ToolCall(id="bad", name=rt.tool.name, arguments_json="{}"), CTX
        )
        self.assertEqual(json.loads(error["content"]), read("error.json"))
        rows = [
            json.loads(line) for line in (folder / "replies.jsonl").read_text().splitlines()
        ]
        calls = [
            ToolCall(
                id=c["id"],
                name=c["function"]["name"],
                arguments_json=c["function"]["arguments"],
            )
            for c in rows[0]["tool_calls"]
        ]
        messages = await batch(rt, calls, CTX)
        self.assertEqual(messages["call_A"], read("empty.json"))
        self.assertEqual(messages, {msg["tool_call_id"]: msg for msg in rows[1:]})

    async def test_approved_high_risk_call_has_no_auto_retry(self):
        handler = AsyncMock(side_effect=TransientToolError())
        runtime = ToolRuntime(ToolDefinition(handler=handler, risk="high"))
        approved = ExecutionContext(
            "u7", CTX.permissions, frozenset({approval_key("u7", CALL)})
        )
        result = await runtime.execute(CALL, approved)
        self.assertFalse(json.loads(result["content"])["error"]["retryable"])
        handler.assert_awaited_once()
