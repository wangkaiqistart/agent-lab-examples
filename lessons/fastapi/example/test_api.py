from fastapi.testclient import TestClient
from main import app

with TestClient(app) as client:
    assert client.get("/health").json() == {"status": "healthy"}
    assert client.post("/agents/", json={"name": "", "bad": 0}).status_code == 422
    response = client.post("/agents/", json={"name": "Reader", "tools": ["read"]})
    assert response.status_code == 201
    url = "/agents/" + str(response.json()["id"])
    assert client.get(url).json()["name"] == "Reader"
    assert client.get("/agents/?search=read&page_size=1").json()["total"] == 1
    assert client.post("/agents/", json={"name": "  "}).status_code == 422
    for change in ({"tools": None}, {"name": " "}, {}):
        assert client.patch(url, json=change).status_code == 422
    updated = client.patch(url, json={"status": "paused", "temperature": 0}).json()
    assert updated["temperature"] == 0 and client.get(url).json() == updated
    assert updated["status"] == "paused" and updated["tools"] == ["read"]
    assert client.delete(url).status_code == 200
    assert client.get(url).status_code == 404

# 单独挂载带鉴权的路由，避免把教学默认配置当成已启用鉴权。
import os
import secrets
from unittest.mock import patch
from fastapi import FastAPI, Depends
from routers import agents_router
from dependencies import verify_api_key

protected = FastAPI()
protected.include_router(agents_router, dependencies=[Depends(verify_api_key)])
key = secrets.token_urlsafe()
with patch.dict(os.environ, AGENT_API_KEY=key), TestClient(protected) as client:
    assert client.get("/agents/").status_code == 401
    assert client.get("/agents/", headers={"X-API-Key": key}).status_code == 200
print("创建、列表、详情、更新、删除和拒绝路径通过")
