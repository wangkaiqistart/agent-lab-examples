from unittest.mock import Mock
import pytest
from app.config import Settings
from app.services import llm_client
from app.models.schemas import ChatRequest

class TestModels:
    def test_list_models(self, client, mock_llm_client):
        result = client.get("/models")
        assert result.status_code == 200
        info = result.json()
        assert info["total"] == len(info["models"]) == 1
        entry, = info["models"]
        assert info["default"] == entry["id"] == "demo"
        assert (entry["name"], entry["provider"]) == ("offline", "local")
        assert entry["description"].strip()
        assert set(entry) == {"id", "provider", "description", "name"}
        mock_llm_client.chat.assert_not_called()

@pytest.mark.parametrize("deep, other, expected", [
    ("", " ", []), ("A", "", ["deepseek"]), (" ", "B", ["openai"]),
    ("A", "B", ["deepseek", "openai"]),
])
def test_catalog_and_request_agree(client, monkeypatch, deep, other, expected):
    # 两个名义上的在线服务全部用测试替身，既不读取实际凭据，也不发送 HTTP。
    factory = Mock()
    monkeypatch.setattr(llm_client, "AsyncOpenAI", factory)
    cfg = Settings(_env_file=None, chat_demo=False, deepseek_api_key="fake-a",
                   openai_api_key="fake-b", deepseek_model=deep, openai_model=other,
                   deepseek_base_url="https://a.invalid", openai_base_url="https://b.invalid")
    target = llm_client.LLMClient(cfg)
    client.app.dependency_overrides[llm_client.get_llm_client] = lambda: target
    try:
        result = client.get("/models")
        assert "fake-" not in result.text and ".invalid" not in result.text
        info = result.json()
        assert [item["id"] for item in info["models"]] == expected
        assert info["default"] == (expected[0] if expected else "none")
        assert factory.call_count == len(expected)
        for alias in [*expected, None] if expected else []:
            _, name = target.get_client(alias)
            request = ChatRequest(model=alias, messages=[dict(role="user", content="排期")], max_tokens=7)
            params = target.arguments(request, name)
            chosen = alias or info["default"]
            limit = "max_completion_tokens" if chosen == "openai" else "max_tokens"
            assert params == dict(model="B" if chosen == "openai" else "A",
                                  messages=[dict(role="user", content="排期")],
                                  temperature=0.7, **{limit: 7})
    finally:
        client.app.dependency_overrides.pop(llm_client.get_llm_client)

@pytest.mark.parametrize("key, address", [("", "https://a.invalid"), (" ", "https://a.invalid"), ("fake", " ")])
def test_skip_unconfigured(key, address):
    cfg = Settings(_env_file=None, chat_demo=False, deepseek_model="A",
                   deepseek_api_key=key, deepseek_base_url=address, openai_model="")
    assert cfg.available_models == []
