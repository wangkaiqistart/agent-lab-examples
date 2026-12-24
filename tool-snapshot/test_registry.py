import asyncio
import unittest
from unittest.mock import AsyncMock

from registry import Registry, Tool, ToolRuntime


class SnapshotTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.r = Registry()
        self.handler = AsyncMock(return_value={"temp": 27})
        self.r.register("weather", Tool("v1", self.handler))
        self.view = self.r.snapshot()
        self.rt = ToolRuntime()

    async def ask(self, view=None, **kw):
        return await self.rt.invoke(
            view or self.view, "c7", "weather", kw.pop("args", {"city": "北京"}), **kw
        )

    async def test_stable(self):
        """工具升级为 v2 后，旧请求会被静默改写吗？

        保留旧快照再注册新定义。
        旧视图读到 v1，重新取快照读到 v2，直接改写旧视图会抛出 TypeError。
        """
        self.r.register("weather", Tool("v2", self.handler))
        self.assertEqual((await self.ask())[2]["version"], "v1")
        self.assertEqual((await self.ask(self.r.snapshot()))[2]["version"], "v2")
        with self.assertRaises(TypeError):
            self.view["weather"] = None

    async def test_six_failures(self):
        self.rt.disabled.add("weather")
        self.assertEqual(await self.ask(), ("c7", "TOOL_DISABLED", None))
        self.rt.disabled.clear()
        self.assertEqual(await self.ask(args={"extra": True}), ("c7", "INVALID_ARGUMENT", None))
        self.assertEqual(await self.ask(allowed=False), ("c7", "PERMISSION_DENIED", None))
        self.rt.available = False
        self.assertEqual(await self.ask(), ("c7", "DEPENDENCY_UNAVAILABLE", None))
        self.handler.assert_not_called()
        self.rt.available = True
        self.handler.return_value = {"unsupported": True}
        self.assertEqual(await self.ask(), ("c7", "INVALID_OUTPUT", None))
        self.handler.assert_awaited_once()
        cancelled = asyncio.Event()

        async def slow(city):
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        self.handler.side_effect = slow
        self.assertEqual(await self.ask(timeout=0.01), ("c7", "TIMEOUT", None))
        self.assertTrue(cancelled.is_set())
        self.assertEqual(self.handler.await_count, 2)

    async def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.r.register("weather", Tool("v1", self.handler))
