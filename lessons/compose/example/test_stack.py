import os
from unittest.mock import AsyncMock, patch
from fakeredis import FakeAsyncRedis
from fastapi.testclient import TestClient

# 在导入应用前指定内存库，避免读取其他环境的连接。
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
from app import main

cache = FakeAsyncRedis(decode_responses=True)
with patch.object(main.redis, "from_url", return_value=cache), TestClient(main.app) as c:
    assert c.get("/health").status_code == 200
    assert c.get("/agents").json() == []
    # 空列表已经预热。模拟数据库提交成功，缓存回填失败。
    with patch.object(cache, "set", new_callable=AsyncMock, side_effect=ConnectionError()) as write:
        created = c.post("/agents", json={"name": "Investigator"})
        assert write.await_count == 1
    assert created.status_code == 201
    path = f"/agents/{created.json()['id']}"
    assert c.get(path).json()["name"] == "Investigator"
    assert c.get("/agents").json() == c.get("/agents").json() == [created.json()]
    with patch.object(cache, "get", new_callable=AsyncMock, side_effect=ConnectionError()) as read:
        assert c.get(path).json() == created.json()
        assert read.await_count == 1
    version = main.revision
    with patch.object(cache, "delete", side_effect=ConnectionError()):
        assert c.delete(path).status_code == 200
    assert main.revision != version  # 旧详情和旧列表仍在 Redis，但不会再命中。
    assert c.get(path).status_code == 404
    assert c.get("/agents").json() == []
    with patch.object(cache, "ping", side_effect=ConnectionError()):
        failed = c.get("/health")
        assert failed.status_code == 503 and failed.json()["database"] == "ok"
        assert failed.json()["redis"] == "error"
    assert c.get("/health").status_code == 200
print("新增与删除后回读一致，健康状态 200 → 503 → 200")
