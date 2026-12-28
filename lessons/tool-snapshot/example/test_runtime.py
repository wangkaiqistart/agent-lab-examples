import asyncio
import unittest
from unittest.mock import AsyncMock

from tool_runtime_demo import Access, Definition, Registry, Runtime


class TicketTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.registry = Registry()
        self.write = AsyncMock(return_value={"ticket_id": "T-8", "status": "created"})
        self.registry.register(Definition("v1", self.write, timeout=0.1))
        self.view = self.registry.snapshot()
        self.runtime = Runtime()
        self.writer = Access("u1", frozenset({"ticket:write"}), frozenset({"c8"}))

    async def call(self, **extra):
        args = {"title": " 退款失败 ", "description": " 未收到退款 "} | extra
        result = await self.runtime.invoke(self.view, "c8", "create_ticket", args, self.writer)
        self.assertEqual(result["tool_call_id"], "c8")
        self.assertEqual(self.runtime.audit[-1][-1], result["code"])
        return result["code"]

    async def test_version_belongs_to_round(self):
        with self.assertRaises(ValueError):
            self.registry.register(Definition("v1", AsyncMock()))
        replacement = AsyncMock()
        self.registry.register(Definition("v2", replacement))
        self.assertEqual(await self.call(), "OK")
        replacement.assert_not_called()
        self.assertEqual(self.write.await_args.args[0].title, "退款失败")
        self.assertEqual(self.registry.snapshot()["create_ticket"].version, "v2")

    async def test_rejected_before_write(self):
        for args in [{"title": "    "}, {"description": " "}, {"approved": True}, {"title": 12}]:
            self.assertEqual(await self.call(**args), "INVALID_ARGUMENT")
        self.runtime.online = False
        self.assertEqual(await self.call(), "DEPENDENCY_UNAVAILABLE")
        self.runtime.disabled.add("create_ticket")
        self.assertEqual(await self.call(), "TOOL_DISABLED")
        self.write.assert_not_called()

    async def test_invalid_receipt(self):
        self.write.return_value = {"ticket_id": "T-8", "status": "error"}
        self.assertEqual(await self.call(), "INVALID_OUTPUT")
        self.write.assert_awaited_once()

    async def test_no_replay_after_timeout(self):
        async def stalled(ticket):
            await asyncio.Event().wait()

        self.write.side_effect = stalled
        self.assertEqual(await self.call(), "TIMEOUT")
        self.write.assert_awaited_once()

    async def test_cancel_is_not_a_business_error(self):
        self.write.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.call()
