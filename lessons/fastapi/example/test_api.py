import os
import secrets
from unittest.mock import patch
from fastapi.testclient import TestClient
from db import FakeDB
from dependencies import get_db
from main import create_app

def check():
    db = FakeDB()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200 and health.json() == {"status": "healthy"}
        assert float(health.headers["X-Elapsed-Ms"]) >= 0
        for invalid in ({"name": "  "}, {"name": "x", "admin": True},
                        {"name": "x", "tools": [" "]}, {"name": "x", "temperature": True}):
            assert client.post("/agents/", json=invalid).status_code == 422
        assert client.get("/agents/").json()["total"] == 0
        for payload in ({"name": " Reader ", "tools": ["read"]},
                        {"name": "助手", "description": "READ 文档"}, {"name": "其他"}):
            response = client.post("/agents/", json=payload)
            assert response.status_code == 201
        listing = client.get("/agents/?search=read&page_size=1&page=2").json()
        assert listing["total"] == 2 and [v["name"] for v in listing["items"]] == ["助手"]
        key = client.get("/agents/?search=reader").json()["items"][0]["id"]
        url = f"/agents/{key}"
        original = client.get(url).json()
        assert original["name"] == "Reader" and original["tools"] == ["read"]
        outside = db.get(key)
        outside["tools"].append("write")
        assert client.get(url).json() == original
        for change in ({"tools": None}, {"name": " "}, {}, {"enabled": False},
                       {"description": "不应保存", "temperature": None}):
            assert client.patch(url, json=change).status_code == 422
            assert client.get(url).json() == original
        for change in ({"description": "只读"}, {"status": "paused", "temperature": 0},
                       {"tools": []}):
            updated = client.patch(url, json=change)
            assert updated.status_code == 200 and client.get(url).json() == updated.json()
            original.update(change)
            original["updated_at"] = updated.json()["updated_at"]
            assert updated.json() == original
        assert client.get("/agents/?status=paused").json()["total"] == 1
        for path in ("/agents/abc", "/agents/0", "/agents/search", "/agents/?page=0",
                     "/agents/?page_size=101", "/agents/?status=unknown"):
            assert client.get(path).status_code == 422
        deleted = client.delete(url)
        assert deleted.status_code == 200 and deleted.json()["ok"] is True
        assert client.get(url).status_code == client.delete(url).status_code == 404
        assert client.patch(url, json={"name": "新名称"}).status_code == 404
        assert client.patch(url, json={}).status_code == 422
        assert client.get("/agents/").json()["total"] == 2

        allowed = "http://localhost:5173"
        headers = {"Origin": allowed, "Access-Control-Request-Method": "PATCH",
                   "Access-Control-Request-Headers": "content-type"}
        preflight = client.options(url, headers=headers)
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == allowed
        headers["Origin"] = "http://localhost:5199"
        assert client.options(url, headers=headers).status_code == 400
        cross = client.get("/agents/", headers={"Origin": headers["Origin"]})
        assert cross.status_code == 200 and "access-control-allow-origin" not in cross.headers

    protected = create_app(protected=True)
    protected.dependency_overrides[get_db] = lambda: db
    key = secrets.token_urlsafe()
    with patch.dict(os.environ, AGENT_API_KEY=key), TestClient(protected) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/agents/").status_code == 401
        bad = {"X-API-Key": "different"}
        assert client.post("/agents/", headers=bad, json={"name": "禁止"}).status_code == 401
        ok = client.get("/agents/", headers={"X-API-Key": key})
        assert ok.status_code == 200 and ok.json()["total"] == 2

if __name__ == "__main__":
    check()
    print("创建、列表、详情、更新、删除和拒绝路径通过")
