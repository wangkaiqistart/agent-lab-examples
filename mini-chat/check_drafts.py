"""操作测试客户端自己的内存字典，不会修改真实会话。"""

from app import app
from fastapi.testclient import TestClient

body = {"messages": [{"role": "user", "content": "还需要审批吗"}]}
with TestClient(app) as client:
    created = client.post("/drafts", json=body)
    assert created.status_code == 201
    path = "/drafts/" + created.json()["id"]
    assert client.get(path).json()["messages"] == body["messages"]
    edited = {**body, "model": "brief"}
    assert client.put(path, json=edited).json()["model"] == "brief"
    assert client.get("/drafts?limit=0").status_code == 422
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
