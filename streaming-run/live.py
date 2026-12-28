"""单进程内存版。创建任务、观察历史、取消执行是三个不同的操作。"""

import asyncio
from contextlib import asynccontextmanager
from uuid import uuid4

from app import RunState
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from frames import encode_sse


async def upstream():
    for text in ("除数", "为零时会抛出异常。"):
        await asyncio.sleep(0.02)
        yield {"text": text}
    yield {"finish_reason": "stop"}
    yield {"usage": {"total_tokens": 12}}


class Session:
    def __init__(self):
        self.state = RunState()
        self.changed = asyncio.Condition()
        self.state.append("run.started")

    async def publish(self, kind, **data):
        async with self.changed:
            if self.state.cancelled and kind != "run.cancelled":
                raise asyncio.CancelledError
            self.state.append(kind, **data)
            self.changed.notify_all()

    async def execute(self, source):
        answer = ""
        usage = None
        stop = None
        try:
            async for part in source():
                if delta := part.get("text"):
                    await self.publish("text.delta", text=delta)
                    answer += delta
                if "finish_reason" in part:
                    stop = part["finish_reason"]
                if "usage" in part:
                    usage = part["usage"]
            if stop == "stop":
                await self.publish("run.completed", text=answer, usage=usage)
            else:
                await self.publish(
                    "run.failed", partial_text=answer, reason=stop or "incomplete"
                )
        except asyncio.CancelledError:
            await self.publish("run.cancelled", partial_text=answer)
        except Exception as exc:
            await self.publish("run.failed", partial_text=answer, reason=type(exc).__name__)

    async def listen(self, last):
        while True:
            async with self.changed:
                await self.changed.wait_for(
                    lambda cursor=last: self.state.closed or len(self.state.events) > cursor + 1
                )
                batch = self.state.subscribe(last)
                closed = self.state.closed
            for item in batch:
                yield encode_sse(item)
                last = item["seq"]
            if closed:
                return


def build(source=upstream):
    jobs = {}

    @asynccontextmanager
    async def life(_):
        try:
            yield
        finally:
            for session, job in jobs.values():
                if not session.state.closed:
                    job.cancel()
            await asyncio.gather(*(job for _, job in jobs.values()), return_exceptions=True)
            jobs.clear()

    api = FastAPI(lifespan=life)

    @api.post("/runs", status_code=202)
    async def create():
        key = uuid4().hex
        session = Session()
        jobs[key] = (session, asyncio.create_task(session.execute(source)))
        # 让生产者进入异常清理区，再向客户端暴露编号。
        await asyncio.sleep(0)
        return {"run_id": key}

    def find(key):
        if key not in jobs:
            raise HTTPException(404, "任务不存在")
        return jobs[key]

    @api.get("/runs/{key}/events")
    async def observe(key: str, last_event_id: int = Header(default=-1)):
        session, _ = find(key)
        if not -1 <= last_event_id < len(session.state.events):
            raise HTTPException(409, "游标超出当前事件范围")
        return StreamingResponse(
            session.listen(last_event_id),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store"},
        )

    @api.post("/runs/{key}/cancel")
    async def cancel(key: str):
        session, job = find(key)
        if not session.state.cancelled and not session.state.closed:
            session.state.cancel_run()
            job.cancel()
        return {"status": "finished" if session.state.closed else "cancelling"}

    return api


api = build()


if __name__ == "__main__":
    from consumer import decode
    from fastapi.testclient import TestClient

    with TestClient(api) as client:
        key = client.post("/runs").json()["run_id"]
        path = f"/runs/{key}/events"
        for last in [-1, 1]:
            response = client.get(path, headers={"Last-Event-ID": str(last)})
            print([e["kind"] for e in decode([response.content], last)])
