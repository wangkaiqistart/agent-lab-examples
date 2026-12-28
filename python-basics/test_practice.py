import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
from async_requests import ReadFailed, fetch, read_all
from transcript import Session, summarize


class MessageFiles(unittest.TestCase):
    def test_sessions_and_false_values(self):
        self.assertEqual(
            summarize(Path("messages.jsonl")), {"甲": ("v2 可以吗", 2), "乙": ("等到周六吗", 1)}
        )
        other = Session()
        self.assertFalse(other.collect({"role": "user", "content": None}))
        self.assertEqual(other.accepted, 0)
        self.assertEqual(Session.collect.__name__, "collect")

    def test_bad_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "记录"
            path.write_text("\n{}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "第 2 行"):
                summarize(path)


class ConcurrentReads(unittest.IsolatedAsyncioTestCase):
    async def test_retry_limit(self):
        client = AsyncMock()
        client.get.side_effect = httpx.ReadTimeout("演示超时")
        pause = AsyncMock()
        with self.assertRaises(ReadFailed) as result:
            await fetch(client, "orders", pause)
        self.assertIsInstance(result.exception.__cause__, httpx.ReadTimeout)
        self.assertEqual(client.get.await_count, 3)
        self.assertEqual([call.args[0] for call in pause.await_args_list], [0.1, 0.2])

    async def test_backoff_releases_only_slot(self):
        seen = []
        other_done = asyncio.Event()

        async def pause(seconds):
            self.assertEqual(seconds, 0.1)
            await other_done.wait()

        async def respond(request):
            seen.append(request.url.path)
            if seen == ["/orders"]:
                raise httpx.ReadTimeout("第一次读取超时")
            if request.url.path == "/stock":
                other_done.set()
            return httpx.Response(200, json={"result": request.url.path})

        rows = await read_all(httpx.MockTransport(respond), ["orders", "stock"], limit=1, pause=pause)
        self.assertEqual(seen, ["/orders", "/stock", "/orders"])
        self.assertEqual(rows, ["/orders", "/stock"])

    async def test_concurrency_and_order(self):
        joined = asyncio.Event()
        active = maximum = 0

        async def respond(request):
            nonlocal active, maximum
            active += 1
            maximum = max(maximum, active)
            if active == 2:
                joined.set()
            await joined.wait()
            active -= 1
            return httpx.Response(200, json={"result": request.url.path})

        rows = await read_all(httpx.MockTransport(respond), ["a", "b", "c"])
        self.assertEqual(rows, ["/a", "/b", "/c"])
        self.assertEqual(maximum, 2)

    async def test_error_cancels_sibling(self):
        started = asyncio.Event()
        cleaned = asyncio.Event()

        async def respond(request):
            if request.url.path == "/bad":
                await started.wait()
                return httpx.Response(400)
            try:
                started.set()
                await asyncio.Event().wait()
            finally:
                cleaned.set()

        with self.assertRaises(ExceptionGroup) as caught:
            await read_all(httpx.MockTransport(respond), ["bad", "wait"])
        self.assertIsInstance(caught.exception.exceptions[0], httpx.HTTPStatusError)
        self.assertTrue(cleaned.is_set())
