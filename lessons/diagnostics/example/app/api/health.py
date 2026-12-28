import asyncio
import time
import redis.asyncio as redis
from fastapi import APIRouter, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from app.core.config import get_settings

router = APIRouter(tags=["Health"])
settings = get_settings()
engine = create_async_engine(settings.database_url.get_secret_value())
started = time.monotonic()

async def check_db():
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))

async def check_redis():
    async with redis.from_url(settings.redis_url.get_secret_value()) as client:
        await client.ping()

async def probe(check):
    try:
        await asyncio.wait_for(check(), timeout=2)
        return "ok"
    except Exception:
        return "error"

async def checks(response):
    db, cache = await asyncio.gather(probe(check_db), probe(check_redis))
    if db != "ok" or cache != "ok":
        response.status_code = 503
    return {"database": db, "redis": cache}

@router.get("/health/live")
async def liveness():
    return {"status": "alive"}

@router.get("/health/ready")
async def readiness(response: Response):
    state = await checks(response)
    status = "not_ready" if response.status_code == 503 else "ready"
    return {"status": status, "checks": state}

@router.get("/health")
async def deep_health(response: Response):
    state = await checks(response)
    return {
        "status": "degraded" if response.status_code == 503 else "healthy",
        "version": settings.app_version,
        "environment": settings.environment,
        "uptime_seconds": int(time.monotonic() - started),
        "checks": state,
    }
