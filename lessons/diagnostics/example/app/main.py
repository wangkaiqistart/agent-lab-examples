import asyncio
import json
import time
from contextlib import asynccontextmanager
import redis.asyncio as redis
from fastapi import FastAPI, Request
from starlette.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StrictBool
from sqlalchemy.ext.asyncio import create_async_engine
from app.api import health
from app.core.config import get_settings
from app.core.logging_config import RequestLog, build_log

class Reply(BaseModel):
    text: str = Field(min_length=1, max_length=80)
    fail: StrictBool = False

def frame(event, **data):
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

async def events(body, record):
    sent = 0
    try:
        sent += 1
        yield frame("delta", text="收到")
        await asyncio.sleep(0)
        if body.fail:
            raise TimeoutError
        sent += 1
        yield frame("delta", text=body.text)
    except TimeoutError:
        record("failed", priority="error", sent=sent)
        yield frame("failed", sent=sent)
    except (asyncio.CancelledError, GeneratorExit):
        record("cancelled", priority="warning", sent=sent)
        raise
    else:
        record("done", sent=sent)
        yield frame("done", sent=sent)

def create_app(settings=None, stream=None):
    settings = settings or get_settings()
    log = build_log(settings, stream)
    dev = settings.environment == "development"

    @asynccontextmanager
    async def lifespan(app):
        state = app.state
        state.settings = settings
        state.started = time.monotonic()
        state.engine = create_async_engine(settings.database_url.get_secret_value(),
                                           pool_pre_ping=True, hide_parameters=True)
        try:
            async with redis.from_url(settings.redis_url.get_secret_value()) as state.cache:
                log.info("app.startup")
                yield
        finally:
            await state.engine.dispose()
            log.info("app.shutdown")

    app = FastAPI(lifespan=lifespan, debug=settings.debug, version=settings.app_version,
                  openapi_url="/openapi.json" if dev else None)
    if dev:
        app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                           allow_methods=["GET", "POST"], allow_headers=["X-Request-ID"],
                           expose_headers=["X-Request-ID"])
    app.add_middleware(RequestLog, log=log)
    app.include_router(health.router)

    @app.post("/reply")
    async def reply(body: Reply, request: Request):
        return StreamingResponse(events(body, request.state.record), media_type="text/event-stream")

    return app

app = create_app()
