import asyncio
import unittest
from dataclasses import replace
from unittest.mock import AsyncMock

from tool_service import setup


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_approval_and_race(self):
        svc, ctx, snap, call = setup()
        self.assertEqual((await svc.invoke(ctx, snap, call))["code"], "APPROVAL_REQUIRED")
        self.assertEqual(svc.writes, 0)
        svc.decide(call.key(ctx), True)
        for altered, code in [
            (replace(ctx, mode="plan"), "READ_ONLY"),
            (replace(ctx, scopes=frozenset()), "PERMISSION_DENIED"),
            (replace(ctx, user="u2"), "OUT_OF_SCOPE"),
        ]:
            self.assertEqual((await svc.invoke(altered, snap, call))["code"], code)
        self.assertEqual(svc.writes, 0)
        results = await asyncio.gather(*(svc.invoke(ctx, snap, call) for _ in range(3)))
        self.assertCountEqual(
            [r["code"] for r in results], ["OK", "ALREADY_APPLIED", "ALREADY_APPLIED"]
        )
        self.assertEqual(svc.writes, 1)

    async def test_policy_order(self):
        svc, ctx, snap, call = setup()
        for variant, code in [
            (replace(call, name="x"), "TOOL_NOT_FOUND"),
            (replace(call, order=""), "INVALID_ARGUMENT"),
            (call, "NOT_VISIBLE"),
        ]:
            result = await svc.invoke(ctx, {}, variant)
            self.assertEqual((result["tool_call_id"], result["code"]), ("c1", code))
        self.assertEqual(svc.tickets, {})
        await svc.invoke(ctx, snap, call)
        svc.decide(call.key(ctx), False)
        self.assertEqual((await svc.invoke(ctx, snap, call))["code"], "REJECTED")
        self.assertEqual(svc.writes, 0)

    async def test_remote_contract(self):
        svc, ctx, snap, call = setup()
        query = replace(call, name="mcp_status")
        read = AsyncMock(return_value={"secret": "不要回填"})
        self.assertEqual((await svc.invoke(ctx, snap, query, read))["code"], "INVALID_OUTPUT")
        self.assertNotIn("不要回填", str(svc.audit))
        self.assertEqual(
            (await svc.invoke(ctx, snap, replace(query, order="B2"), read))["code"],
            "OUT_OF_SCOPE",
        )
        read.assert_awaited_once()

    async def test_read_timeout(self):
        svc, ctx, snap, call = setup()

        async def stalled(record):
            await asyncio.Event().wait()

        r = await svc.invoke(ctx, snap, replace(call, name="order_get_status"), stalled)
        await svc.runtime.drain()
        self.assertEqual(r["code"], "TOOL_TIMEOUT")
        self.assertEqual(svc.runtime.count, 2)
