import os
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

# 导入应用前就进入演示模式，不让本机的在线配置成为测试入口。
os.environ["CHAT_DEMO"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["LOG_LEVEL"] = "INFO"
from app.config import get_settings
from app.main import app
from app.services.llm_client import get_llm_client

@pytest.fixture
def client():
    get_settings.cache_clear()
    get_llm_client.cache_clear()
    try:
        with TestClient(app) as http:
            yield http
    finally:
        get_settings.cache_clear()
        get_llm_client.cache_clear()

@pytest.fixture
def sample_chat_request():
    return dict(model="demo", temperature=0.7, max_tokens=100, messages=[
        {"role": "system", "content": "只复述已确认的发版安排"},
        {"role": "user", "content": "谁确认了发版时间？"},
    ])

@pytest.fixture
def mock_llm_response():
    return dict(model="deepseek-chat", content="值班同学已确认。",
                usage=dict(prompt_tokens=15, completion_tokens=10, total_tokens=25))

@pytest.fixture
def mock_llm_client(client, monkeypatch, mock_llm_response):
    target = get_llm_client()
    monkeypatch.setattr(target, "chat", AsyncMock(return_value=mock_llm_response))
    return target
