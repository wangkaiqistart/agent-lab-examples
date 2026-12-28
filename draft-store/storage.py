"""草稿持久化实验。单人、本机、虚构内容。"""

import os
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry
from sqlalchemy import URL, create_engine, select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Draft(Base):
    __tablename__ = "drafts"
    id: Mapped[str] = mapped_column(primary_key=True)
    revision: Mapped[int]
    body: Mapped[str]


class Content(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    body: str = Field(min_length=1, max_length=500)


class Edit(Content):
    # 两种数据库共用 PostgreSQL INTEGER 的范围，更新后也不能溢出。
    revision: int = Field(ge=1, le=2**31 - 2, strict=True)


def cache_key(key: str, revision: int) -> str:
    return f"draft:v1:{key}:{revision}"


def create_app(url: URL | str, cache: Redis | None = None) -> FastAPI:
    """给每个测试新建数据库和缓存，避免上一条用例留下状态。
    服务生命周期结束后释放连接。"""
    engine = create_engine(url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(_app):
        try:
            # 单进程实验使用建表。真实共享数据库需要独立的迁移步骤。
            Base.metadata.create_all(engine)
            yield
        finally:
            engine.dispose()
            if cache is not None:
                cache.close()

    app = FastAPI(title="Draft Store", lifespan=lifespan)

    @app.exception_handler(OperationalError)
    async def db_unavailable(_request, _exc):
        return JSONResponse(status_code=503, content={"detail": "数据库暂时不可用"})

    @app.get("/health/ready")
    def ready():
        with Session(engine) as db:
            db.execute(select(Draft.id).limit(1))
        return {"ready": True}

    @app.post("/drafts", status_code=201)
    def save(data: Content):
        key = uuid4().hex
        with Session(engine) as db, db.begin():
            db.add(Draft(id=key, revision=1, body=data.body))
        return {"id": key, "revision": 1}

    @app.get("/drafts/{key}")
    def read(key: str, response: Response):
        """只读取与当前版本配对的缓存。
        缓存不可用时回到数据库取正文。"""
        # 用数据库的版本定位缓存。节省正文读取，不消除查版本这一次 SQL。
        with Session(engine) as db:
            revision = db.scalar(select(Draft.revision).where(Draft.id == key))
            if revision is None:
                raise HTTPException(404, "草稿不存在")
            if cache is not None:
                try:
                    body = cache.get(cache_key(key, revision))
                except RedisError:
                    body = None
                if body is not None:
                    response.headers["X-Source"] = "cache"
                    return {"revision": revision, "body": body}
            # 两次查询之间可发生提交。回填时用实际读到的行版本。
            row = db.get(Draft, key)
            if row is None:
                raise HTTPException(404, "草稿不存在")
            result = {"revision": row.revision, "body": row.body}

        if cache is not None:
            try:
                cache.set(cache_key(key, result["revision"]), result["body"], ex=60)
            except RedisError:
                pass  # 可重建的副本失败时返回数据库结果。
        response.headers["X-Source"] = "database"
        return result

    @app.put("/drafts/{key}")
    def edit(key: str, data: Edit):
        """将预期版本写进更新条件。
        若未修改目标记录，再根据资源是否存在区分冲突和缺失。"""
        with Session(engine) as db, db.begin():
            # 在同一条语句里比较并更新版本，避免两个写者先后通过独立的检查。
            changed = db.execute(
                update(Draft)
                .where(Draft.id == key, Draft.revision == data.revision)
                .values(body=data.body, revision=Draft.revision + 1)
            )
            if changed.rowcount != 1:
                if db.get(Draft, key) is None:
                    raise HTTPException(404, "草稿不存在")
                raise HTTPException(409, "版本已变化，请重新读取")
        # 即使旧键没有及时删除，后续请求也会按新版本读。
        if cache is not None:
            try:
                cache.delete(cache_key(key, data.revision))
            except RedisError:
                pass
        return {"id": key, "revision": data.revision + 1}

    return app


def local() -> FastAPI:
    """默认连接本目录的 SQLite。Compose 使用专用实验数据库和缓存。"""
    if os.getenv("DRAFT_STACK") == "compose":
        url = URL.create(
            "postgresql+psycopg",
            username="draft",
            password=os.environ["DRAFT_DB_PASSWORD"],
            host="db",
            database="draft",
            query={"connect_timeout": "3"},
        )
        cache = Redis(
            host="cache",
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
            retry=Retry(NoBackoff(), 0),
        )
        return create_app(url, cache)
    return create_app("sqlite:///drafts.sqlite3")
