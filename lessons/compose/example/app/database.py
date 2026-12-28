import os
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"请设置 {name}")
    return value

engine = create_async_engine(required("DATABASE_URL"), pool_pre_ping=True, hide_parameters=True)
sessions = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with sessions() as db:
        yield db
