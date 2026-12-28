import asyncio
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from pydantic import ValidationError

if not __debug__:
    raise SystemExit("请启用断言")
# 先覆盖运行参数，所有缓存检查都在测试里替换。
os.environ.update(DATABASE_URL="sqlite+aiosqlite:///:memory:", REDIS_URL="redis://localhost:6379/0",
                  ENVIRONMENT="staging", DEBUG="false", LOG_LEVEL="INFO", PROBE_TIMEOUT="0.2",
                  LLM_API_KEY="fixture-only", APP_VERSION="demo-7")
from app import main
from app.api import health
from app.core.config import Settings
from app.core.logging_config import ALLOWED

with TemporaryDirectory() as tmp:
    env = Path(tmp) / "test.env"
    env.write_text("ENVIRONMENT=production\n")
    assert Settings(_env_file=env).environment == "staging"
    assert Settings(_env_file=env, environment="development").environment == "development"
    with patch.dict(os.environ, {}, clear=True):
        urls = {"database_url": "local-only", "redis_url": "local-only"}
        assert Settings(_env_file=env, **urls).environment == "production"
        assert Settings(_env_file=None, **urls).environment == "development"
        try:
            Settings(_env_file=None)
        except ValidationError as exc:
            assert {err["loc"][0] for err in exc.errors()} == {"database_url", "redis_url"}
        else:
            raise AssertionError("缺少依赖地址")
for bad in ({"environment": "prod"}, {"debug": True}, {"redis_url": " "}, {"probe_timeout": 0}):
    try:
        Settings(_env_file=None, **bad)
    except ValidationError:
        continue
    raise AssertionError("错误配置被放行")

buffer = io.StringIO()
app = main.create_app(Settings(_env_file=None), stream=buffer)
client_id = "partner-7"
source = hashlib.sha256(client_id.encode()).hexdigest()[:16]
def answer(c, fail):
    return c.post("/reply", headers={"X-Request-ID": client_id}, json={"text": "私人正文", "fail": fail})

async def slow(state):
    await asyncio.sleep(3)
    return True

with TestClient(app) as c:
    assert c.get("/docs").status_code == 404
    with patch.object(app.state.cache, "ping", new=AsyncMock(return_value=True)):
        assert c.get("/health/ready").status_code == 200
        with patch.object(health, "check_db", return_value=False):
            assert c.get("/health/ready").status_code == 503
    with patch.object(health, "check_redis", side_effect=ConnectionError("内部错误文本")) as offline:
        live = c.get("/health/live")
        assert live.status_code == 200 and offline.await_count == 0
        broken = c.get("/health/ready")
        detail = c.get("/health")
        assert broken.status_code == detail.status_code == 503
        assert detail.json()["checks"] == {"database": "ok", "redis": "error"}
        assert detail.json()["version"] == "demo-7" and detail.json()["uptime_seconds"] >= 0
        assert "内部错误文本" not in detail.text
    for value in (False, None, 1, "false", "error"):
        with patch.object(health, "check_redis", return_value=value):
            assert c.get("/health/ready").status_code == 503
    with patch.object(health, "check_redis", new=slow):
        timeout = c.get("/health/ready")
        assert timeout.status_code == 503 and timeout.json()["checks"]["redis"] == "timeout"
    with patch.object(health, "check_redis", return_value=True):
        restored = c.get("/health/ready")
        assert restored.status_code == 200 and restored.json()["status"] == "ready"
        failed, done = answer(c, True), answer(c, False)
        assert c.get("/health/ready").status_code == 200

    for r, kinds in [(failed, ["delta", "failed"]), (done, ["delta", "delta", "done"])]:
        assert r.status_code == 200
        assert [line[7:] for line in r.text.splitlines() if line.startswith("event: ")] == kinds
    assert "私人正文" in done.text
    assert len({r.headers["X-Request-ID"] for r in (live, broken, detail, timeout, restored, failed, done)}) == 7

raw = buffer.getvalue()
for forbidden in ("私人正文", "fixture-only", "内部错误文本", "redis://", "sqlite+", client_id):
    assert forbidden not in raw
rows = [json.loads(line) for line in raw.splitlines()]
assert all(set(entry) <= ALLOWED for entry in rows)
for response, end, count in ((failed, "failed", 1), (done, "done", 2)):
    trace = [r for r in rows if r.get("request_id") == response.headers["X-Request-ID"]]
    assert [r["event"] for r in trace] == ["request.received", "response.headers_ready", end]
    assert {r["external_ref"] for r in trace} == {source}
    assert trace[1]["status"] == response.status_code and trace[-1]["sent"] == count
    times = [r["elapsed_ms"] for r in trace]
    assert 0 <= times[0] <= times[1] <= times[2]
for response in (live, broken, timeout, restored):
    starts = [r for r in rows if r.get("request_id") == response.headers["X-Request-ID"]
              and r["event"] == "response.headers_ready"]
    assert len(starts) == 1 and starts[0]["status"] == response.status_code

async def cancel():
    phases = []
    def record(event, **fields):
        phases.append(event)
    iterator = main.events(main.Reply(text="本机样本"), record)
    assert (await anext(iterator)).startswith("event: delta")
    try:
        await iterator.athrow(asyncio.CancelledError())
    except asyncio.CancelledError:
        assert phases == ["cancelled"]
    else:
        raise AssertionError("取消必须继续抛出")

asyncio.run(cancel())
dev = main.create_app(Settings(_env_file=None, environment="development"), io.StringIO())
with TestClient(dev) as c:
    assert c.get("/docs").status_code == 200
    r = c.get("/health/live", headers={"Origin": "http://localhost:5173"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
print("存活 200｜就绪 200 → 503 → 200｜两次 HTTP 200 分别 failed、done｜取消单列｜应用日志已核对")
