from threading import Lock
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field


class Tool(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")


app = FastAPI()
tools: dict[str, Tool] = {}
lock = Lock()


@app.middleware("http")
async def trace(request, call_next):
    response = await call_next(request)
    response.headers["X-Request-ID"] = uuid4().hex
    return response


@app.get("/tools")
def list_tools():
    with lock:
        return list(tools.values())


@app.get("/tools/{name}")
def get_tool(name: str):
    with lock:
        if name not in tools:
            raise HTTPException(404, "工具不存在")
        return tools[name]


@app.post("/tools", status_code=201)
def register_tool(item: Tool):
    with lock:
        if item.name in tools:
            raise HTTPException(409, "工具已存在")
        tools[item.name] = item
        return item


@app.delete("/tools/{name}")
def delete_tool(name: str):
    with lock:
        if name not in tools:
            raise HTTPException(404, "工具不存在")
        return tools.pop(name)
