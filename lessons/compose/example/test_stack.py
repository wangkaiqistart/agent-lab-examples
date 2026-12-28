import os
from unittest.mock import AsyncMock, patch
from fakeredis import FakeAsyncRedis
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

os.environ.update(DATABASE_URL="sqlite+aiosqlite:///:memory:", REDIS_URL="redis://localhost:6379/0")
from app import main

if not __debug__:
    raise SystemExit("请启用断言")
cache = FakeAsyncRedis(decode_responses=True)
headers = {"Idempotency-Key": "create-7"}
body = {"name": "Investigator"}

with patch.object(main.redis, "from_url", return_value=cache), TestClient(main.app) as c:
    def create(data=body, h=headers):
        return c.post("/agents", json=data, headers=h)

    def read(path, expected, source):
        result = c.get(path)
        assert result.status_code == 200 and result.json() == expected
        assert result.headers["X-Source"] == source

    def keys():
        return set(c.portal.call(cache.keys, "*"))

    assert c.get("/health").status_code == 200
    assert create(h={}).status_code == 422
    assert create({"name": " "}).status_code == 422
    for number, expected in [(0, 422), (2**31 - 1, 404), (2**31, 422), (2**63, 422)]:
        target = f"/agents/{number}"
        assert c.get(target).status_code == expected
        assert c.delete(target).status_code == expected
    read("/agents", [], "database")
    read("/agents", [], "cache")
    empty_keys = keys()
    assert len(empty_keys) == 1

    # 提交前故障应回滚，旧空列表仍然正确，原请求号也没有被占用。
    with patch.object(main.AsyncSession, "commit", side_effect=SQLAlchemyError("fixture")):
        assert create().status_code == 503
    read("/agents", [], "cache")

    with patch.object(cache, "set", new=AsyncMock(side_effect=ConnectionError())) as write:
        created = create()
        assert write.await_count == 1
    assert created.status_code == 201 and created.headers["X-Cache"] == "write_failed"
    row = created.json()
    path = f"/agents/{row['id']}"
    assert keys() == empty_keys
    read("/agents", [row], "database")
    read(path, row, "database")
    read("/agents", [row], "cache")
    read(path, row, "cache")
    again = create({"name": " Investigator ", "temperature": 0.7})
    assert again.status_code == 200 and again.json() == row
    assert create({"name": "Other"}).status_code == 409
    with patch.object(cache, "get", new=AsyncMock(side_effect=ConnectionError())):
        read(path, row, "database")
        read("/agents", [row], "database")

    old = keys()
    assert len(old - empty_keys) == 2
    assert any(k.endswith(":agent:" + str(row["id"])) for k in old)
    with (patch.object(cache, "ping", side_effect=ConnectionError()),
          patch.object(cache, "delete", side_effect=ConnectionError()) as delete,
          patch.object(cache, "get", side_effect=ConnectionError()),
          patch.object(cache, "set", side_effect=ConnectionError())):
        degraded = c.get("/health")
        assert degraded.status_code == 503 and degraded.json()["database"] == "ok"
        assert degraded.json()["redis"] == "error"
        assert c.delete(path).status_code == 200
        delete.assert_not_called()  # 删除记录不需要先连上 Redis
    assert keys() == old
    assert c.get("/health").status_code == 200
    assert c.get(path).status_code == 404
    read("/agents", [], "database")
    read("/agents", [], "cache")
    assert keys() > old
    assert create().status_code == 410
    assert c.delete(path).status_code == 404
    fresh = create(h={"Idempotency-Key": "create-8"})
    assert fresh.status_code == 201 and fresh.json()["id"] != row["id"]
    assert c.get(path).status_code == 404
    read("/agents", [fresh.json()], "database")
    # 提交已经发生，客户端却没收到成功回执。重试同号要读回那一条。
    commit = main.AsyncSession.commit
    async def lose_reply(session):
        await commit(session)
        raise SQLAlchemyError("提交回执丢失")
    lost = {"Idempotency-Key": "create-9"}
    with patch.object(main.AsyncSession, "commit", new=lose_reply):
        assert create(h=lost).status_code == 503
    recovered = create(h=lost)
    assert recovered.status_code == 200
    read("/agents", [recovered.json(), fresh.json()], "database")
    with patch.object(main, "check_db", return_value=False):
        failed = c.get("/health")
        assert failed.status_code == 503 and failed.json()["redis"] == "ok"
    assert c.get("/health").status_code == 200
print("创建 201｜同号重试 200｜旧键仍在，删除后详情 404、列表为空｜就绪 200 → 503 → 200")
