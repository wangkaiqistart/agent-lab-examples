"""验证拒绝的请求没有留下草稿。单看一个状态码还不够。"""

from app import app
from fastapi.testclient import TestClient

with TestClient(app) as client:
    response = client.post("/drafts", json={"messages": []})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "messages"]
    assert client.get("/drafts").json() == {"ids": []}
