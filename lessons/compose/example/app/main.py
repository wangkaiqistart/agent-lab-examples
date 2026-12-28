import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import uuid4
import redis.asyncio as redis
from fastapi import Depends, FastAPI, Header, HTTPException, Path, Response
from fastapi.responses import JSONResponse
from pydantic import TypeAdapter
from redis.exceptions import RedisError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import Base, engine, get_db, required
from app.models import Agent, Receipt, Version
from app.schemas import AgentResponse, CreateAgentRequest

@asynccontextmanager
async def lifespan(app):
    # 首次建表只用于单个本地实例。共享环境应在接流量前单独完成迁移。
    global redis_client
    redis_client = redis.from_url(required("REDIS_URL"), decode_responses=True,
                                  socket_connect_timeout=1, socket_timeout=1)
    try:
        async with engine.begin() as setup:
            await setup.run_sync(Base.metadata.create_all)
            if await setup.scalar(select(Version.value).where(Version.id == 1)) is None:
                await setup.execute(Version.__table__.insert().values(id=1, value=uuid4().hex))
        yield
    finally:
        await redis_client.aclose()
        await engine.dispose()

app = FastAPI(lifespan=lifespan)
Session = Annotated[AsyncSession, Depends(get_db)]
# PostgreSQL 主键是 INTEGER，离线测试也用同一范围。
AgentId = Annotated[int, Path(ge=1, le=2**31 - 1)]
rows = TypeAdapter(list[AgentResponse])

@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    # 连接断开时，仅凭异常无法断定另一端是否完成提交。
    return JSONResponse({"detail": "数据库操作未确认，创建时请用原请求号重试"}, status_code=503)

async def check_db():
    async with engine.connect() as conn:
        return bool(await conn.scalar(select(Version.value).where(Version.id == 1)))

async def check(fn):
    try:
        return "ok" if await asyncio.wait_for(fn(), timeout=2) is True else "error"
    except Exception:
        return "error"

@app.get("/health")
async def health(response: Response):
    db, cache = await asyncio.gather(check(check_db), check(redis_client.ping))
    ok = db == cache == "ok"
    response.status_code = 200 if ok else 503
    return {"status": "healthy" if ok else "degraded", "database": db, "redis": cache}

async def cache_key(db, name):
    version = (await db.execute(select(Version.value).where(Version.id == 1))).scalar_one()
    return f"{version}:{name}"

async def commit_change(db):
    # 修改与新版本同一事务提交。旧查询即使晚到，也只会填回旧版本的键。
    version = uuid4().hex
    result = await db.execute(update(Version).where(Version.id == 1).values(value=version))
    if result.rowcount != 1:
        raise SQLAlchemyError("缺少版本记录")
    await db.commit()
    return version

async def cached(key, decode):
    try:
        raw = await redis_client.get(key)
        return None if raw is None else decode(raw)
    except (RedisError, OSError, ValueError):
        logging.warning("缓存读取失败，改查数据库")
        return None

async def remember(key, data, ttl):
    try:
        await redis_client.set(key, data, ex=ttl)
        return "stored"
    except (RedisError, OSError):
        logging.warning("缓存写入失败，保留数据库操作结果")
        return "write_failed"

async def replay(db, receipt, payload, response):
    if receipt.payload != payload:
        raise HTTPException(409, "同一请求号的内容已变化")
    agent = await db.get(Agent, receipt.agent_id)
    if agent is None:
        raise HTTPException(410, "该请求创建的配置已删除")
    response.status_code = 200
    response.headers["X-Cache"] = "replay"
    return AgentResponse.model_validate(agent)

@app.post("/agents", status_code=201)
async def create_agent(req: CreateAgentRequest, response: Response, db: Session,
                       idempotency_key: str = Header(pattern=r"^[A-Za-z0-9_-]{1,64}$")) -> AgentResponse:
    payload = req.model_dump_json()
    receipt = await db.get(Receipt, idempotency_key)
    if receipt:
        return await replay(db, receipt, payload, response)
    agent = Agent(**req.model_dump())
    try:
        db.add(agent)
        await db.flush()
        db.add(Receipt(key=idempotency_key, payload=payload, agent_id=agent.id))
        version = await commit_change(db)
    except IntegrityError:
        # 两个同号请求都没查到回执时，由数据库唯一约束决定哪个提交。
        await db.rollback()
        receipt = await db.get(Receipt, idempotency_key)
        if receipt is None:
            raise
        return await replay(db, receipt, payload, response)
    row = AgentResponse.model_validate(agent)
    response.headers["X-Cache"] = await remember(f"{version}:agent:{row.id}", row.model_dump_json(), 300)
    return row

@app.get("/agents")
async def list_agents(response: Response, db: Session) -> list[AgentResponse]:
    key = await cache_key(db, "agents:list")
    data = await cached(key, rows.validate_json)
    if data is not None:  # 空列表也能命中
        response.headers["X-Source"] = "cache"
        return data
    agents = (await db.scalars(select(Agent).order_by(Agent.id.desc()))).all()
    data = [AgentResponse.model_validate(a) for a in agents]
    await remember(key, rows.dump_json(data), 60)
    response.headers["X-Source"] = "database"
    return data

@app.get("/agents/{agent_id}")
async def get_agent(agent_id: AgentId, response: Response, db: Session) -> AgentResponse:
    key = await cache_key(db, f"agent:{agent_id}")
    row = await cached(key, AgentResponse.model_validate_json)
    if row is not None:
        response.headers["X-Source"] = "cache"
        return row
    agent = await db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(404, "配置不存在")
    row = AgentResponse.model_validate(agent)
    await remember(key, row.model_dump_json(), 300)
    response.headers["X-Source"] = "database"
    return row

@app.delete("/agents/{agent_id}")
async def delete_agent(agent_id: AgentId, db: Session):
    agent = await db.get(Agent, agent_id, with_for_update=True)
    if agent is None:
        raise HTTPException(404, "配置不存在")
    await db.delete(agent)
    await commit_change(db)
    return {"ok": True}
