from app import config
from app.services.llm_client import get_llm_client

class TestHealth:
    def test_root_returns_info(self, client):
        home = client.get("/")
        assert home.status_code == 200
        body = home.json()
        assert body["name"] == config.get_settings().app_name
        assert body["version"] == config.get_settings().app_version
        assert (body["health"], body["models"], body["demo"]) == ("/health", "/models", "/demo")
        assert client.get(body["demo"]).status_code == 200

    def test_liveness(self, client):
        live = client.get("/health/live")
        assert (live.status_code, live.json()) == (200, {"status": "alive"})
        assert live.headers["X-Request-ID"]

    def test_readiness(self, client, mock_llm_client):
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json() == {"status": "ready", "models": 1}
        mock_llm_client.chat.assert_not_called()

    def test_health_returns_models_count(self, client, mock_llm_client):
        result = client.get("/health")
        assert result.status_code == 200
        data = result.json()
        assert (data["models_available"], data["status"]) == (1, "healthy")
        assert type(data["uptime_seconds"]) is int and data["uptime_seconds"] >= 0
        assert data["environment"] == "development"
        mock_llm_client.chat.assert_not_called()

def test_not_ready_when_unconfigured(client, monkeypatch):
    monkeypatch.setattr(get_llm_client(), "models", {})
    ready = client.get("/health/ready")
    assert ready.status_code == 503 and ready.json()["status"] == "not_ready"
    assert client.get("/health/live").status_code == 200
    detail = client.get("/health").json()
    assert detail["status"] == "degraded" and detail["models_available"] == 0
    assert client.get("/models").json() == dict(models=[], default="none", total=0)
