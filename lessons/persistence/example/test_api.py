from contextlib import chdir
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient

# 在空目录首次导入服务，确保测试不会碰已有的 agent.db。
with TemporaryDirectory() as folder, chdir(folder):
    from main import app
    from database import engine
    with TestClient(app) as client:
        body = {"name": "reader"}
        assert client.post("/agents", json={"name": ""}).status_code == 422
        response = client.post("/agents", json=body)
        assert response.status_code == 201
        assert client.post("/agents", json=body).status_code == 409
        url = "/agents/" + str(response.json()["id"])
        assert client.patch(url, json={"name": "editor"}).status_code == 200
        assert client.get(url).json()["name"] == "editor"
        assert client.post("/agents", json={"name": "other"}).status_code == 201
        assert client.patch(url, json={"name": "other"}).status_code == 409
        assert client.get(url).json()["name"] == "editor"
        for invalid in ({"name": None}, {"name": " "}, {"max_tokens": True}, {"fake": 3}):
            assert client.patch(url, json=invalid).status_code == 422
        assert client.patch(url, json={"system_prompt": "核对", "is_active": False}).is_success
        changed = client.patch(url, json={"system_prompt": None}).json()
        assert changed["system_prompt"] is None and changed["is_active"] is False
        assert client.get("/agents?is_active=false&limit=1").json() == [changed]
        assert client.get("/agents?limit=0").status_code == 422
        largest = 2**63 - 1
        assert client.get(f"/agents?skip={largest}").json() == []
        assert client.get(f"/agents?skip={largest + 1}").status_code == 422
        for number, expected in [(0, 422), (largest, 404), (largest + 1, 422)]:
            target = f"/agents/{number}"
            assert client.get(target).status_code == expected
            assert client.patch(target, json=body).status_code == expected
            assert client.delete(target).status_code == expected
        assert client.delete(url).status_code == 204
        assert client.get(url).status_code == 404
    engine.dispose()
print("临时库的写入、更新、读回和删除通过")
