"""AI Agent 平台 API —— FastAPI + PostgreSQL + Redis"""
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import redis.asyncio as redis
from redis.exceptions import RedisError
from uuid import uuid4
import logging
import os
import json

from app.database import get_db, engine, Base
from app.models import Agent
from app.schemas import CreateAgentRequest, AgentResponse

from contextlib import asynccontextmanager
from fastapi import Response

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

@asynccontextmanager
async def lifespan(app):
    global redis_client
    redis_client = redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=1, socket_timeout=1)
    try:
        # 仅用于本地建表，正式环境单独管理迁移。
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield
    finally:
        await redis_client.aclose()
        await engine.dispose()

app = FastAPI(title="AI Agent Platform", version="0.1.0", lifespan=lifespan)

revision = uuid4().hex

def advance():
    # 在下一次 await 前更换前缀。较早发出的查询只能回填旧键。
    global revision
    revision = uuid4().hex

async def read_cache(key):
    try:
        raw = await redis_client.get(key)
        return json.loads(raw) if raw is not None else None
    except (RedisError, OSError, ValueError):
        logging.warning("读取缓存失败，改查数据库")
        return None

async def write_cache(key, value, ttl):
    try:
        await redis_client.set(key, value, ex=ttl)
    except (RedisError, OSError):
        logging.warning("缓存未更新，本次返回数据库结果")


@app.get("/health")
async def health(response: Response):
    """健康检查——同时检查数据库和 Redis 连通性"""
    db_ok = True
    redis_ok = True

    try:
        async with engine.connect() as conn:
            await conn.execute(select(1))
    except Exception:
        db_ok = False

    try:
        await redis_client.ping()
    except Exception:
        redis_ok = False

    if not (db_ok and redis_ok):
        response.status_code = 503
    return {
        "status": "healthy" if (db_ok and redis_ok) else "degraded",
        "database": "ok" if db_ok else "error",
        "redis": "ok" if redis_ok else "error",
    }

@app.post("/agents", response_model=AgentResponse, status_code=201)
async def create_agent(req: CreateAgentRequest, db: AsyncSession = Depends(get_db)):
    """创建一个 Agent"""
    agent = Agent(name=req.name, model=req.model, temperature=req.temperature)
    db.add(agent)
    await db.commit()
    advance()
    return_row = AgentResponse.model_validate(agent)
    await write_cache(f"{revision}:agent:{agent.id}", return_row.model_dump_json(), 300)
    return agent

@app.get("/agents", response_model=list[AgentResponse])
async def list_agents(db: AsyncSession = Depends(get_db)):
    """获取 Agent 列表（带缓存）"""
    cache_key = f"{revision}:agents:list"

    # 先查缓存
    cached = await read_cache(cache_key)
    if cached is not None:
        return cached

    # 缓存未命中，查数据库
    result = await db.execute(select(Agent).order_by(Agent.created_at.desc()))
    agents = result.scalars().all()

    # 数据转成可以 JSON 序列化的格式
    data = [AgentResponse.model_validate(a).model_dump(mode="json") for a in agents]

    # 写入缓存（60 秒过期）
    await write_cache(cache_key, json.dumps(data), 60)

    return agents

@app.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个 Agent"""
    # 先查缓存
    cache_key = f"{revision}:agent:{agent_id}"
    cached = await read_cache(cache_key)
    if cached is not None:
        return cached

    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    await write_cache(cache_key, AgentResponse.model_validate(agent).model_dump_json(), 300)
    return agent

@app.delete("/agents/{agent_id}")
async def delete_agent(agent_id: int, db: AsyncSession = Depends(get_db)):
    """删除 Agent"""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    await db.delete(agent)
    await db.commit()

    advance()
    return {"ok": True}
