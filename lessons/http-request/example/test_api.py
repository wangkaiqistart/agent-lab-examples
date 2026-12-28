from fastapi.testclient import TestClient
from tool_api import app

with TestClient(app) as client:
    body = {"name": "find"}
    responses = [client.post("/tools", json=data) for data in ({}, body, {"name": " find "})]
    assert [r.status_code for r in responses] == [422, 201, 409]
    assert len({r.headers["X-Request-ID"] for r in responses}) == 3
    assert client.get("/tools/find").json() == body
    assert client.get("/tools").json() == [body]
    assert client.delete("/tools/find").json() == body
    assert client.get("/tools/find").status_code == 404
    assert client.delete("/tools/find").status_code == 404
    for name in ("find/x", " ", 1, None):
        assert client.post("/tools", json={"name": name}).status_code == 422
    print("工具注册、查询、冲突与删除通过")
