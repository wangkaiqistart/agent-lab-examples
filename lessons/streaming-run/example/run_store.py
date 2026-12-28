"""只在单进程的一个事件循环里使用。提交事件时不挂起，读者各自持有游标。"""

import asyncio
from time import monotonic
from uuid import uuid4

from events import TERMINAL, RunEvent, encode_sse


class Run:
    def __init__(self):
        self.run_id = uuid4().hex
        self.started = monotonic()
        self.events = []
        self.status = "running"
        self.changed = asyncio.Event()
        self.worker = None
        self.attempts = 0
        self.emit("run.started")

    @property
    def closed(self):
        return self.events[-1].type in TERMINAL

    def emit(self, kind, **data):
        if self.events and self.closed:
            raise RuntimeError("终态后不能再写事件")
        self.events.append(RunEvent(self.run_id, len(self.events), kind, data))
        if kind in TERMINAL:
            self.status = kind.split(".")[1]
        # 唤醒当前所有读者，再为下一批事件准备独立信号。
        self.changed.set()
        self.changed = asyncio.Event()

    def cancel(self):
        if self.status == "running":
            self.status = "cancelling"
            self.worker.cancel()
        return self.status

    async def subscribe(self, last):
        while True:
            if last + 1 < len(self.events):
                last += 1
                yield encode_sse(self.events[last])
            elif self.closed:
                return
            else:
                try:
                    await asyncio.wait_for(self.changed.wait(), timeout=10)
                except TimeoutError:
                    yield b": heartbeat\n\n"
