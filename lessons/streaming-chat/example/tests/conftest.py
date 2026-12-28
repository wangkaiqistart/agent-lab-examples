import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock
from app.config import get_settings
from app.services.llm_client import get_llm_client
from app.main import app

@pytest.fixture
def client(monkeypatch):
    # 即使本地配置了模型，也不连接真实服务。
    monkeypatch.setenv("CHAT_DEMO", "true")
    get_settings.cache_clear()
    get_llm_client.cache_clear()
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()

@pytest.fixture
def sample_chat_request():
    """测试用的聊天请求数据"""
    return {
        "model": "demo",
        "messages": [
            {"role": "system", "content": "你是助手"},
            {"role": "user", "content": "你好"},
        ],
        "temperature": 0.7,
        "max_tokens": 100,
    }

@pytest.fixture
def mock_llm_response():
    """模拟 LLM 返回的数据"""
    return {
        "content": "你好！有什么可以帮助你的？",
        "usage": {
            "prompt_tokens": 15,
            "completion_tokens": 10,
            "total_tokens": 25,
        },
        "model": "deepseek-chat",
    }

@pytest.fixture
def mock_llm_client(client, monkeypatch, mock_llm_response):
    instance = get_llm_client()
    monkeypatch.setattr(instance, "chat", AsyncMock(return_value=mock_llm_response))
    return instance
