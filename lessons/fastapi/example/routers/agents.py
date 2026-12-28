from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Path, Query
from dependencies import get_db
from db import FakeDB
from models import (
    AgentListResponse, AgentResponse, AgentStatus, CreateAgentRequest, UpdateAgentRequest,
)

router = APIRouter(prefix="/agents", tags=["配置"])
Database = Annotated[FakeDB, Depends(get_db)]
AgentId = Annotated[int, Path(gt=0)]

def require_record(row):
    if row is None:
        raise HTTPException(404, detail="指定的 Agent 不存在")
    return row

@router.post("/", status_code=201, response_model=AgentResponse)
async def create_agent(body: CreateAgentRequest, db: Database):
    return db.create(body.model_dump())

@router.get("/", summary="筛选配置并分页", response_model=AgentListResponse)
async def list_agents(
    db: Database, status: AgentStatus | None = None,
    search: str = Query(default="", max_length=200),
    page_size: int = Query(default=20, ge=1, le=100),
    page: int = Query(default=1, ge=1),
):
    term = search.strip().casefold()
    matches = [
        row for row in db.list_all()
        if (status is None or row["status"] == status)
        and any(term in row[field].casefold() for field in ("name", "description"))
    ]
    first = (page - 1) * page_size
    return {"items": matches[first:first + page_size], "total": len(matches),
            "page": page, "page_size": page_size}

@router.get("/{agent_id}", summary="按编号读配置", response_model=AgentResponse)
async def get_agent(agent_id: AgentId, db: Database):
    return require_record(db.get(agent_id))

@router.patch("/{agent_id}", summary="只修改传入的字段，不接受 null", response_model=AgentResponse)
async def update_agent(agent_id: AgentId, body: UpdateAgentRequest, db: Database):
    changes = body.model_dump(exclude_unset=True, mode="json")
    return require_record(db.update(agent_id, changes))

@router.delete("/{agent_id}")
async def delete_agent(agent_id: AgentId, db: Database):
    if not db.delete(agent_id):
        raise HTTPException(404, detail="指定的 Agent 不存在")
    return {"ok": True, "message": f"已删除 Agent {agent_id}"}
