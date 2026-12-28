import asyncio
import time
from fastapi import APIRouter, Request, Response
from sqlalchemy import select

router = APIRouter()

async def check_db(state):
    async with state.engine.connect() as conn:
        value = await conn.scalar(select(1))
        return type(value) is int and value == 1

async def check_redis(state):
    return await state.cache.ping() is True

async def probe(check, state):
    try:
        answer = await asyncio.wait_for(check(state), timeout=state.settings.probe_timeout)
        return "ok" if answer is True else "error"
    except TimeoutError:
        return "timeout"
    except Exception:
        # 依赖返回的原始错误可能带地址或凭据。
        return "error"

async def checks(state, response):
    db, cache = await asyncio.gather(probe(check_db, state), probe(check_redis, state))
    response.status_code = 200 if db == cache == "ok" else 503
    return {"database": db, "redis": cache}

@router.get("/health/live")
async def live():
    return {"status": "alive"}

@router.get("/health/ready")
async def ready(request: Request, response: Response):
    result = await checks(request.app.state, response)
    return {"status": "ready" if response.status_code == 200 else "not_ready", "checks": result}

@router.get("/health")
async def details(request: Request, response: Response):
    state = request.app.state
    result = await checks(state, response)
    return {"status": "healthy" if response.status_code == 200 else "degraded",
            "checks": result, "environment": state.settings.environment,
            "version": state.settings.app_version,
            "uptime_seconds": int(time.monotonic() - state.started)}
