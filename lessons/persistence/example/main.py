from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Agent
from schemas import AgentCreate, AgentResponse, AgentUpdate


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(lifespan=lifespan)
DB = Annotated[Session, Depends(get_db)]
MAX_INT = 2**63 - 1
AgentId = Annotated[int, Path(ge=1, le=MAX_INT)]


def save(db, row):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "记录违反数据约束，请检查名称是否重复") from None
    db.refresh(row)
    return row


@app.post("/agents", status_code=201, response_model=AgentResponse)
def create_agent(data: AgentCreate, db: DB):
    item = Agent(**data.model_dump())
    db.add(item)
    return save(db, item)


@app.get("/agents", response_model=list[AgentResponse])
def list_agents(db: DB, skip: int = Query(0, ge=0, le=MAX_INT), limit: int = Query(20, ge=1, le=100),
                is_active: bool | None = None):
    query = select(Agent).order_by(Agent.created_at.desc(), Agent.id.desc())
    if is_active is not None:
        query = query.where(Agent.is_active == is_active)
    return db.scalars(query.offset(skip).limit(limit)).all()


@app.get("/agents/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: AgentId, db: DB):
    row = db.get(Agent, agent_id)
    if row is None:
        raise HTTPException(404, "未找到 Agent")
    return row


@app.patch("/agents/{agent_id}", response_model=AgentResponse)
def update_agent(agent_id: AgentId, data: AgentUpdate, db: DB):
    row = get_agent(agent_id, db)
    for name, value in data.model_dump(exclude_unset=True).items():
        setattr(row, name, value)
    return save(db, row)


@app.delete("/agents/{agent_id}", status_code=204)
def delete_agent(agent_id: AgentId, db: DB):
    db.delete(get_agent(agent_id, db))
    db.commit()


@app.get("/health")
def health():
    return {"status": "ok"}
