from fastapi import FastAPI, HTTPException
from uuid import uuid4

app = FastAPI()
tools = {}

@app.middleware("http")
async def trace(request, call_next):
    response = await call_next(request)
    response.headers["X-Request-ID"] = uuid4().hex
    return response

@app.get("/tools")
def list_tools():
    return list(tools.values())

@app.get("/tools/{tool_name}")
def get_tool(tool_name: str):
    if tool_name not in tools:
        raise HTTPException(404, "工具不存在")
    return tools[tool_name]

@app.post("/tools", status_code=201)
def register_tool(item: dict):
    name = item.get("name")
    if not isinstance(name, str) or not name.strip():
        raise HTTPException(422, "缺少工具名")
    name = name.strip()
    item["name"] = name
    if name in tools:
        raise HTTPException(409, "工具已存在")
    tools[name] = item
    return item

@app.delete("/tools/{tool_name}")
def delete_tool(tool_name: str):
    get_tool(tool_name)
    return tools.pop(tool_name)
