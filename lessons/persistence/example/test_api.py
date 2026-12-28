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
        assert client.delete(url).status_code == 204
        assert client.get(url).status_code == 404
    engine.dispose()
print("临时库的写入、更新、读回和删除通过")
