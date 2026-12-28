"""本机练习。启动命令为 python3 -m uvicorn app:app --host 127.0.0.1。"""

import asyncio
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from loop import start
from model_adapter import sample
from pydantic import BaseModel, Field
from run_store import Run


class CreateRunRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=500)


def create_app(provider=sample):
    runs = {}

    @asynccontextmanager
    async def lifespan(app):
        yield
        for run in runs.values():
            run.cancel()
        await asyncio.gather(*(r.worker for r in runs.values()), return_exceptions=True)
        runs.clear()

    app = FastAPI(lifespan=lifespan)

    def get_run(key):
        if key not in runs:
            raise HTTPException(404, "没有这次运行")
        return runs[key]

    @app.post("/v1/runs", status_code=201)
    async def create(body: CreateRunRequest):
        run = Run()
        runs[run.run_id] = run
        start(run, body.prompt, provider)
        return {"run_id": run.run_id, "status": run.status}

    @app.get("/v1/runs/{run_id}/events")
    async def events(run_id: str, last_event_id: Annotated[int, Header(ge=-1)] = -1):
        run = get_run(run_id)
        if last_event_id >= len(run.events):
            raise HTTPException(409, "游标超过已有事件")
        return StreamingResponse(
            run.subscribe(last_event_id),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache, no-transform",
                "X-Accel-Buffering": "no",
            },
        )

    @app.post("/v1/runs/{run_id}/cancel")
    async def cancel(run_id: str):
        return {"status": get_run(run_id).cancel()}

    return app


app = create_app()
