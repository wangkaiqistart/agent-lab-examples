from access import build, demo
from fastapi.testclient import TestClient


def test_preflight_does_not_read_data():
    assert demo() == ([200, 401, 403, 200], 1)


def test_origin_has_its_own_policy():
    app = build({"marker": "alice"}, "http://127.0.0.1:4321")
    with TestClient(app) as client:
        headers = {"Origin": "http://other.invalid", "Access-Control-Request-Method": "GET"}
        assert client.options("/notes/alice", headers=headers).status_code == 400
        assert app.state.lookups == 0
        # 测试客户端没有浏览器的读取限制。服务端仍须独立做资源检查。
        r = client.get("/notes/alice", headers={**headers, "Authorization": "Bearer marker"})
        assert r.status_code == 200
        assert "access-control-allow-origin" not in r.headers
        assert "marker" not in r.text
