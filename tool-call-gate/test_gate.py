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


class ContractTests(unittest.IsolatedAsyncioTestCase):
    """检查工具可见性、调用关联和恢复。所有替身只读本地样本。"""

    async def test_hidden_tool_is_not_an_empty_result(self):
        from conversation import chat, scripted

        runtime = ToolRuntime(ToolDefinition())
        no_read = ExecutionContext("u7", frozenset())
        rows = await chat(scripted, runtime, no_read, "有哪些待处理订单？")
        self.assertEqual([m["role"] for m in rows], ["user", "assistant"])
        self.assertIn("没有可用的订单查询工具", rows[-1]["content"])
        self.assertEqual(runtime.trace, [])

    async def test_duplicate_in_one_turn_is_rejected_before_execution(self):
        from conversation import chat, scripted

        async def duplicate(messages, tools):
            reply = await scripted(messages, tools)
            reply["tool_calls"] *= 2
            return reply

        handler = AsyncMock(side_effect=search_orders)
        runtime = ToolRuntime(ToolDefinition(handler=handler))
        with self.assertRaisesRegex(ValueError, "重复调用编号"):
            await chat(duplicate, runtime, CTX, "查两笔订单")
        handler.assert_not_called()

    async def test_wrong_result_id_never_reaches_next_turn(self):
        from conversation import chat, scripted

        rt = ToolRuntime(ToolDefinition())
        rt.execute = AsyncMock(
            return_value={"role": "tool", "tool_call_id": "other", "content": "{}"}
        )
        with self.assertRaisesRegex(ValueError, "调用关联错误"):
            await chat(scripted, rt, CTX, "待处理订单")

    async def test_high_risk_batch_is_not_implicit_read(self):
        handler = AsyncMock(side_effect=search_orders)
        rt = ToolRuntime(ToolDefinition(handler=handler, risk="high"))
        with self.assertRaises(ValueError):
            await batch(rt, [CALL], CTX)
        handler.assert_not_called()

    async def test_approval_is_bound_to_original_text(self):
        """参数含义相同，为什么还要求重新审批？

        两次输入经校验后相等，但这个示例的审批键绑定原始 JSON。
        先送多一个空格的文本，确认未执行，再送已获批的原文，确认恰好执行一次。
        """
        handler = AsyncMock(side_effect=search_orders)
        rt = ToolRuntime(ToolDefinition(handler=handler, risk="high"))
        approved = ExecutionContext(
            "u7", CTX.permissions, frozenset({approval_key("u7", CALL)})
        )
        spaced = CALL.model_copy(update={"arguments_json": '{"status": "pending"}'})
        parse = rt.tool.input_model.model_validate_json
        self.assertEqual(parse(spaced.arguments_json), parse(CALL.arguments_json))
        await rt.execute(spaced, approved)
        self.assertEqual(rt.trace[-1]["code"], "APPROVAL_REQUIRED")
        handler.assert_not_called()
        await rt.execute(CALL, approved)
        self.assertEqual(rt.trace[-1]["code"], "OK")
        handler.assert_awaited_once()

    async def test_same_error_code_different_retry_policy(self):
        for error, count, retryable in [
            (TransientToolError(), 3, True),
            (RuntimeError(), 1, False),
        ]:
            handler = AsyncMock(side_effect=error)
            rt = ToolRuntime(ToolDefinition(handler=handler), backoff=0)
            row = await rt.execute(CALL, CTX)
            failure = json.loads(row["content"])["error"]
            self.assertEqual(failure["code"], "UPSTREAM_ERROR")
            self.assertEqual(failure["retryable"], retryable)
            self.assertEqual(handler.await_count, count)

    async def test_only_public_fields_and_real_filter(self):
        from conversation import model_request

        rt = ToolRuntime(ToolDefinition())
        payload = model_request([], rt.model_tools(CTX))
        self.assertEqual(payload["tool_choice"], "auto")
        spec = payload["tools"][0]["function"]
        self.assertEqual(set(spec), {"name", "description", "parameters"})
        self.assertEqual(
            set(spec["parameters"]["properties"]), {"status", "created_from", "limit"}
        )
        self.assertEqual(model_request([], []), {"messages": []})
        for raw in [
            '{"status":"paid","role":"admin"}',
            '{"status":"paid","approved":true}',
            '{"status":"paid","limit":51}',
            '{"status":"unknown"}',
        ]:
            await rt.execute(CALL.model_copy(update={"arguments_json": raw}), CTX)
            self.assertEqual(
                rt.trace[-1], {"id": "A", "code": "INVALID_ARGUMENT", "attempt": 0}
            )

    async def test_only_complete_function_proposals_can_start_a_batch(self):
        from conversation import chat, scripted

        async def malformed(messages, tools):
            reply = await scripted(messages, tools)
            reply["tool_calls"].append({"type": "function", "function": {"name": CALL.name}})
            return reply

        handler = AsyncMock(side_effect=search_orders)
        rt = ToolRuntime(ToolDefinition(handler=handler))
        with self.assertRaises(ValueError):
            await chat(malformed, rt, CTX, "查两个状态")
        handler.assert_not_called()

    async def test_repeated_id_and_turn_budget_are_different_stops(self):
        from conversation import chat, scripted

        async def repeated(messages, tools):
            return await scripted(messages[:1], tools)

        for limit, reason in [(1, "本轮到达上限"), (2, "重复调用编号")]:
            rt = ToolRuntime(ToolDefinition())
            with self.assertRaisesRegex(RuntimeError if limit == 1 else ValueError, reason):
                await chat(repeated, rt, CTX, "待处理订单", limit=limit)
            self.assertEqual(rt.trace, [{"id": "call_A", "attempt": 1, "code": "OK"}])

    async def test_creation_date_is_only_a_lower_bound(self):
        """起始日包含当天及以后的记录。不能用它单独表达“仅昨天”或“仅某一天”要求。"""
        rt = ToolRuntime(ToolDefinition())
        for start, ids in [
            ("2026-07-31", ["A", "C"]),
            ("2026-08-01", ["A", "C"]),
            ("2026-08-02", []),
        ]:
            raw = json.dumps({"created_from": start})
            row = await rt.execute(CALL.model_copy(update={"arguments_json": raw}), CTX)
            orders = json.loads(row["content"])["orders"]
            self.assertEqual([order["order_id"] for order in orders], ids)


class ScenarioTests(unittest.IsolatedAsyncioTestCase):
    """把展示用记录和独立的业务断言一起校验，防止只更新快照就让回归通过。"""

    async def test_published_cases_match_real_roundtrips(self):
        from pathlib import Path

        from scenarios import collect

        records = await collect()
        fixture = Path(__file__).with_name("cases.json")
        self.assertEqual(json.loads(fixture.read_text(encoding="utf-8")), records)
        for item in records:
            self.assertEqual(set(item["proposed"]), set(item["observed"]))
            self.assertEqual(list(item["observed"]), [t["id"] for t in item["trace"]])
            self.assertEqual(item["attempts"], sum(t["attempt"] for t in item["trace"]))

    async def test_direct_hidden_and_rejected_are_distinct(self):
        from scenarios import replay

        direct = await replay("direct")
        hidden = await replay("hidden")
        denied = await replay("denied")
        self.assertEqual(direct["visible"], ["search_orders"])
        self.assertEqual(direct["proposed"], {})
        self.assertEqual(hidden["visible"], denied["visible"])
        self.assertEqual(hidden["visible"], [])
        self.assertEqual(hidden["observed"], {})
        self.assertEqual(denied["observed"]["call_A"]["error"]["code"], "PERMISSION_DENIED")
        self.assertEqual([row["attempts"] for row in (direct, hidden, denied)], [0, 0, 0])

    async def test_repair_changes_call_retry_keeps_call(self):
        """两次回答都查到订单 A，模型轮次与处理器次数为何不同？

        参数修正需要另一条提议，原调用拒绝时没有进入处理器。
        瞬时故障由 Runtime 重试，只有一个调用编号和一条最终结果。
        """
        from scenarios import replay

        repair = await replay("repair")
        retry = await replay("retry")
        self.assertEqual((repair["rounds"], repair["attempts"]), (3, 1))
        self.assertEqual(repair["proposed"], {"call_A": {}, "call_B": {"status": "pending"}})
        self.assertEqual(repair["observed"]["call_A"]["error"]["code"], "INVALID_ARGUMENT")
        self.assertEqual((retry["rounds"], retry["attempts"]), (2, 2))
        self.assertEqual(retry["trace"], [{"id": "call_A", "attempt": 2, "code": "OK"}])
        self.assertEqual(repair["observed"]["call_B"], retry["observed"]["call_A"])

    async def test_reverse_completion_keeps_partial_success(self):
        """两次同名调用逆序返回，怎样避免把超时说成空结果？

        检查第二条调用先返回订单 C，第一条仅返回 TIMEOUT。
        最终回答必须同时保留成功事实和待处理状态尚未核实的限制。
        """
        from scenarios import replay

        mixed = await replay("mixed")
        self.assertEqual(list(mixed["proposed"]), ["call_A", "call_B"])
        self.assertEqual(list(mixed["observed"]), ["call_B", "call_A"])
        self.assertEqual(mixed["observed"]["call_B"]["orders"][0]["order_id"], "C")
        self.assertEqual(mixed["observed"]["call_A"]["error"]["code"], "TIMEOUT")
        self.assertEqual(mixed["answer"], "已付款订单有 C。待处理查询超时，暂时无法确认。")

    async def test_invalid_output_never_reaches_the_answer(self):
        from scenarios import replay

        normal = await replay("single")
        rejected = await replay("output")
        self.assertEqual(normal["attempts"], 1)
        self.assertEqual(normal["observed"]["call_A"]["orders"][0]["order_id"], "A")
        self.assertEqual(rejected["attempts"], 1)
        self.assertEqual(rejected["observed"]["call_A"]["error"]["code"], "INVALID_OUTPUT")
        self.assertNotIn("user_id", json.dumps(rejected))
        self.assertNotIn("订单有 A", rejected["answer"])
