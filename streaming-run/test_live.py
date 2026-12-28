import asyncio
import unittest

from consumer import decode
from fastapi.testclient import TestClient
from frames import encode_sse
from live import build


class Client(unittest.TestCase):
    def test_all_splits(self):
        events = [
            {"seq": seq, "kind": "text.delta", "data": {"text": text}}
            for seq, text in enumerate(["你好", "第 2 行\n。"])
        ]
        raw = (": 心跳\n\n" + "".join(map(encode_sse, events))).replace("\n", "\r\n").encode()
        for i in range(len(raw) + 1):
            self.assertEqual(list(decode([raw[:i], raw[i:]])), events)
        self.assertEqual(list(decode([raw, raw])), events)
        with self.assertRaises(EOFError):
            list(decode([raw[:-1]]))
        with self.assertRaises(ValueError):
            list(decode([encode_sse(events[1]).encode()]))

    def test_reconnect(self):
        calls = []

        async def model():
            calls.append(1)
            yield {"text": "甲"}
            yield {"text": "乙"}
            yield {"finish_reason": "stop"}
            yield {"usage": {"total_tokens": 12}}

        with TestClient(build(model)) as c:
            key = c.post("/runs").json()["run_id"]
            url = f"/runs/{key}/events"
            rows = list(decode([c.get(url).content]))
            self.assertEqual(rows[-1]["data"], {"text": "甲乙", "usage": {"total_tokens": 12}})
            self.assertEqual(
                list(decode([c.get(url, headers={"Last-Event-ID": "1"}).content], 1)), rows[2:]
            )
            self.assertEqual(c.get(url, headers={"Last-Event-ID": "8"}).status_code, 409)
            self.assertEqual(len(calls), 1)
            self.assertEqual(c.post(f"/runs/{key}/cancel").json()["status"], "finished")

    def test_closing_one_listener_does_not_cancel_the_run(self):
        from live import Session

        async def exercise():
            session = Session()
            first = session.listen(-1)
            self.assertIn("run.started", await anext(first))
            await first.aclose()
            self.assertFalse(session.state.cancelled)
            await session.publish("text.delta", text="甲")
            await session.publish("run.completed", text="甲", usage=None)
            chunks = [frame.encode() async for frame in session.listen(0)]
            self.assertEqual(
                [e["kind"] for e in decode(chunks, 0)], ["text.delta", "run.completed"]
            )

        asyncio.run(exercise())

    def test_cancel_during_generation(self):
        released = []

        async def model():
            try:
                yield {"text": "甲"}
                await asyncio.Event().wait()
            finally:
                released.append(1)

        with TestClient(build(model)) as c:
            key = c.post("/runs").json()["run_id"]
            self.assertEqual(c.post(f"/runs/{key}/cancel").json()["status"], "cancelling")
            c.post(f"/runs/{key}/cancel")
            rows = list(decode([c.get(f"/runs/{key}/events").content]))
            self.assertEqual(
                [r["kind"] for r in rows], ["run.started", "text.delta", "run.cancelled"]
            )
            self.assertEqual(rows[-1]["data"]["partial_text"], "甲")
            self.assertEqual(released, [1])

    def test_partial_timeout(self):
        async def model():
            yield {"text": "甲"}
            raise TimeoutError()

        with TestClient(build(model)) as c:
            key = c.post("/runs").json()["run_id"]
            rows = list(decode([c.get(f"/runs/{key}/events").content]))
            self.assertEqual(rows[-1]["kind"], "run.failed")
            self.assertEqual(rows[-1]["data"]["partial_text"], "甲")

    def test_text_end_cannot_be_replaced_or_extended(self):
        for start, tail in [
            ("length", {"finish_reason": "stop"}),
            ("stop", {"text": "不应出现"}),
            ("stop", {"tool_calls": ["不应执行"]}),
        ]:
            with self.subTest(start=start, tail=tail):

                async def model(reason=start, extra=tail):
                    yield {"text": "已发", "finish_reason": reason}
                    yield extra

                with TestClient(build(model)) as c:
                    key = c.post("/runs").json()["run_id"]
                    rows = list(decode([c.get(f"/runs/{key}/events").content]))
                self.assertEqual(
                    [r["kind"] for r in rows], ["run.started", "text.delta", "run.failed"]
                )
                self.assertEqual(rows[-1]["data"]["partial_text"], "已发")
