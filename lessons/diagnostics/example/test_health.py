import os
from unittest.mock import patch
from fastapi.testclient import TestClient

os.environ.update(
    DATABASE_URL="sqlite+aiosqlite:///:memory:",
    REDIS_URL="redis://localhost:6379/0",
    ENVIRONMENT="development",
)
from app import main
from app.api import health

with TestClient(main.app) as c:
    with patch.object(health, "check_redis", side_effect=ConnectionError()):
        live = c.get("/health/live")
        ready = c.get("/health/ready")
        detail = c.get("/health")
        assert live.status_code == 200 and ready.status_code == 503
        assert detail.json()["checks"] == {"database": "ok", "redis": "error"}
        assert detail.status_code == 503 and detail.json()["status"] == "degraded"
    with patch.object(health, "check_redis", return_value=None):
        restored = c.get("/health/ready")
        assert restored.status_code == 200 and restored.json()["status"] == "ready"
    ids = {r.headers["X-Request-Id"] for r in (live, ready, detail, restored)}
    assert len(ids) == 4
print("进程存活，依赖故障时未就绪，恢复后就绪，四次请求编号互异")
