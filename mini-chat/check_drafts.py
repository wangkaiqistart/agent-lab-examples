"""操作当前 Mini Chat 应用实例的草稿字典，不会修改真实会话。"""

from app import app
from fastapi.testclient import TestClient

body = {"messages": [{"role": "user", "content": "还需要审批吗"}]}
with TestClient(app) as client:
    created = client.post("/drafts", json=body)
    assert created.status_code == 201
    path = "/drafts/" + created.json()["id"]
    # 新开客户端仍访问同一个应用实例。清空浏览器或重连都不会重置这份草稿。
    with TestClient(app) as second:
        assert second.get(path).json()["messages"] == body["messages"]
    assert client.get(path).json()["messages"] == body["messages"]
    edited = {**body, "model": "brief"}
    assert client.put(path, json=edited).json()["model"] == "brief"
    assert client.get("/drafts?limit=0").status_code == 422
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
