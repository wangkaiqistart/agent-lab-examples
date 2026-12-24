import asyncio
import unittest

from deadline import Runtime


class DeadlineTests(unittest.IsolatedAsyncioTestCase):
    async def test_late_result(self):
        """调用方收到超时后，处理器还可能写入吗？

        用事件暂停接到取消信号的处理器。
        超时时回执列表为空，放行后能读到“已受理”。
        回收任务后待处理集合必须清空。
        """
        release = asyncio.Event()
        receipts = []

        async def stubborn():
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                await release.wait()
                receipts.append("已受理")
                return "late"

        rt = Runtime()
        status, _ = await rt.invoke(stubborn, risk="write", idempotent=True)
        self.assertEqual(status, "TOOL_TIMEOUT")
        self.assertEqual(receipts, [])
        release.set()
        self.assertEqual(await rt.drain(), ["late"])
        self.assertEqual(receipts, ["已受理"])
        self.assertFalse(rt.pending)

    async def test_attempts(self):
        for kind, idem, count in [("write", True, 1), ("read", True, 4), ("read", False, 1)]:
            rt = Runtime()
            await rt.invoke(asyncio.Event().wait, risk=kind, idempotent=idem)
            self.assertEqual(rt.count, count)
            await rt.drain()

    async def test_fast(self):
        rt = Runtime()
        self.assertEqual(
            await rt.invoke(lambda: asyncio.sleep(0, result=7), risk="read", idempotent=True),
            ("OK", 7),
        )
        self.assertEqual(rt.count, 1)
