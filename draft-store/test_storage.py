"""全部使用临时 SQLite 文件。缓存由可控制失败时机的内存替身提供。"""

from unittest.mock import Mock, call

import pytest
from check_restart import wait_ready
from fastapi.testclient import TestClient
from redis import RedisError
from sqlalchemy import URL
from storage import cache_key, create_app


class Cache:
    def __init__(self):
        self.data = {}
        self.down = False
        self.closed = False

    def check(self):
        if self.down:
            raise RedisError("缓存不可用")

    def get(self, key):
        self.check()
        return self.data.get(key)

    def set(self, key, body, ex):
        self.check()
        assert ex == 60
        self.data[key] = body

    def delete(self, key):
        self.check()
        self.data.pop(key, None)

    def close(self):
        self.closed = True


@pytest.fixture
def url(tmp_path):
    return URL.create("sqlite", database=str(tmp_path / "db.sqlite"))


@pytest.fixture
def api(url):
    cache = Cache()
    with TestClient(create_app(url, cache)) as client:
        yield client, cache
    assert cache.closed


def create(client):
    response = client.post("/drafts", json={"body": " 周五 "})
    assert response.status_code == 201
    assert response.json()["revision"] == 1
    return "/drafts/" + response.json()["id"]


def test_reopen_file_without_cache(url):
    with TestClient(create_app(url)) as client:
        path = create(client)
    with TestClient(create_app(url)) as other:
        assert other.get("/health/ready").json() == {"ready": True}
        response = other.get(path)
        assert response.headers["X-Source"] == "database"
        assert response.json() == {"revision": 1, "body": "周五"}


def test_old_refill_and_conflict(api):
    """旧缓存被迟到的请求重新填回，能覆盖已保存的新草稿吗？

    把正文更新为“周六”后手动填回旧键。
    带 v1 的迟到写入应返回 409，随后从数据库读到“周六”与 v2，下一次才命中新缓存。
    """
    client, cache = api
    path = create(client)
    old = cache_key(path.rsplit("/", 1)[1], 1)
    assert client.get(path).headers["X-Source"] == "database"
    assert client.get(path).headers["X-Source"] == "cache"
    assert cache.data[old] == "周五"
    response = client.put(path, json={"body": "周六", "revision": 1})
    assert response.json()["revision"] == 2
    assert old not in cache.data
    cache.data[old] = "周五"
    assert client.put(path, json={"body": "周日", "revision": 1}).status_code == 409
    latest = client.get(path)
    assert latest.headers["X-Source"] == "database"
    assert latest.json() == {"revision": 2, "body": "周六"}
    assert client.get(path).headers["X-Source"] == "cache"


def test_cache_outage_and_recovery(api):
    client, cache = api
    path = create(client)
    assert client.get(path).status_code == 200
    cache.down = True
    assert client.get("/health/ready").status_code == 200
    assert client.put(path, json={"body": "周六", "revision": 1}).status_code == 200
    assert client.get(path).headers["X-Source"] == "database"
    cache.down = False
    assert client.get(path).json() == {"revision": 2, "body": "周六"}
    assert client.get(path).headers["X-Source"] == "cache"


def test_separate_resources(api):
    client, _ = api
    a, b = create(client), create(client)
    assert a != b
    assert client.put(a, json={"body": "周一", "revision": 1}).status_code == 200
    assert client.get(b).json() == {"revision": 1, "body": "周五"}
    assert client.get(a).json() == {"revision": 2, "body": "周一"}


def test_not_found(api):
    client, _ = api
    path = "/drafts/unknown"
    assert client.get(path).status_code == 404
    assert client.put(path, json={"body": "周一", "revision": 1}).status_code == 404


@pytest.mark.parametrize(
    "payload", [{}, {"body": " "}, {"body": "字" * 501}, {"body": "x", "id": "y"}]
)
def test_invalid_create(api, payload):
    client, _ = api
    assert client.post("/drafts", json=payload).status_code == 422


@pytest.mark.parametrize("revision", [0, -1, None, True, "1", 1.1, 2**31 - 1, 2**63])
def test_invalid_revision_does_not_change_content(api, revision):
    client, _ = api
    path = create(client)
    assert client.put(path, json={"revision": revision, "body": "周四"}).status_code == 422
    assert client.get(path).json() == {"revision": 1, "body": "周五"}


def test_largest_writable_revision(api):
    client, _ = api
    path = create(client)
    # 输入范围合法，但不是草稿当前的版本。
    assert client.put(path, json={"body": "不应写入", "revision": 2**31 - 2}).status_code == 409
    assert client.get(path).json() == {"revision": 1, "body": "周五"}


def test_sql_example():
    # 独立的 SQLite 事务验证文中的条件写入。已有的 v1 只能被修改一次。
    import sqlite3
    from contextlib import closing
    from pathlib import Path

    import one_row

    assert one_row.Draft.__tablename__ == "draft"
    sql = Path(__file__).with_name("revision.sql").read_text()
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE drafts (id INTEGER PRIMARY KEY, body TEXT, revision INTEGER)")
        db.execute("INSERT INTO drafts VALUES (7,'周五',1)")
        assert db.execute(sql, dict(body="周六", id=7, expected=1)).rowcount == 1
        assert db.execute(sql, dict(body="周日", id=7, expected=1)).rowcount == 0
        assert db.execute("SELECT body, revision FROM drafts WHERE id=7").fetchone() == (
            "周六",
            2,
        )


def test_cache_hit_still_reads_revision(url, monkeypatch):
    import storage
    from sqlalchemy import create_engine, event

    engine = create_engine(url)
    monkeypatch.setattr(storage, "create_engine", lambda *args, **kwargs: engine)
    queries = []

    @event.listens_for(engine, "before_cursor_execute")
    def record(_conn, _cursor, sql, *_args):
        if sql.lstrip().upper().startswith("SELECT"):
            queries.append(sql)

    with TestClient(create_app(url, Cache())) as client:
        path = create(client)
        assert client.get(path).headers["X-Source"] == "database"
        queries.clear()
        assert client.get(path).headers["X-Source"] == "cache"
        assert len(queries) == 1
        assert "revision" in queries[0] and "body" not in queries[0]


def test_ready_probe_can_recover_from_connect_timeout(monkeypatch):
    request = Mock(side_effect=[TimeoutError(), ConnectionRefusedError(), {"ready": True}])
    monkeypatch.setattr("check_restart.time.sleep", Mock())
    wait_ready(Mock(), request)
    assert request.call_args_list == [call("GET", "/health/ready", timeout=3)] * 3


def test_probe_does_not_restart_the_deadline(monkeypatch):
    # 第一次探测在超时前 0.2 秒才获得执行机会。没有余量再发第二次。
    request = Mock(side_effect=TimeoutError)
    clock = Mock(monotonic=Mock(side_effect=[0, 14.8, 15, 15]))
    monkeypatch.setattr("check_restart.time", clock)
    with pytest.raises(RuntimeError, match="服务启动失败"):
        wait_ready(Mock(), request)
    request.assert_called_once_with("GET", "/health/ready", timeout=pytest.approx(0.2))


def test_invalid_ready_response_is_not_retried():
    request = Mock(return_value={"ready": False})
    with pytest.raises(RuntimeError, match="就绪探针返回异常"):
        wait_ready(Mock(), request)
    request.assert_called_once()
