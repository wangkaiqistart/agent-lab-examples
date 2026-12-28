"""聊天接口测试"""
import pytest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from app.services.llm_client import get_llm_client


@pytest.mark.parametrize("reason, text, success", [
    ("stop", "完整回答", True), ("length", "只答了一半", False),
    (None, "提前断流", False), ("stop", "  ", False),
])
def test_provider_end_state(client, monkeypatch, sample_chat_request, reason, text, success):
    # 在 SDK 边界替换响应，保留适配器、路由和 SSE 编码。
    provider = MagicMock()
    monkeypatch.setattr(get_llm_client(), "get_client", lambda _: (provider, "demo"))
    choice = SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=reason)
    answer = SimpleNamespace(choices=[choice], usage=None, model="demo")
    stream = MagicMock()
    stream.__aenter__.return_value = stream

    def chunk(content, end):
        delta = SimpleNamespace(content=content)
        return SimpleNamespace(choices=[SimpleNamespace(delta=delta, finish_reason=end)])

    frames = [chunk(text, None)]
    if reason:
        frames.append(chunk(None, reason))
    stream.__aiter__.return_value = [*frames, SimpleNamespace(choices=[])]
    provider.chat.completions.create = AsyncMock(side_effect=[answer, stream])
    ordinary = client.post("/chat", json=sample_chat_request)
    sse = client.post("/chat/stream", json=sample_chat_request)
    assert ordinary.status_code == (200 if success else 502)
    assert sse.status_code == 200
    assert ("[DONE]" in sse.text) == success
    assert ('"error"' in sse.text) != success


class TestChat:
    """测试 /chat 和 /chat/stream 接口"""

    def test_chat_returns_response(self, client, sample_chat_request, mock_llm_client):
        """POST /chat —— 返回正确的聊天响应"""
        response = client.post("/chat", json=sample_chat_request)
        assert response.status_code == 200
        data = response.json()

        assert "id" in data
        assert data["model"] == "deepseek-chat"
        assert "content" in data
        assert "usage" in data
        assert "total_tokens" in data["usage"]

    def test_chat_rejects_empty_messages(self, client):
        """POST /chat —— 空消息列表返回 422"""
        response = client.post("/chat", json={
            "model": "deepseek",
            "messages": [],
        })
        assert response.status_code == 422  # Pydantic 校验失败

    def test_chat_rejects_invalid_model(self, client):
        """POST /chat —— 无效模型名返回 400"""
        response = client.post("/chat", json={
            "model": "nonexistent-model",
            "messages": [{"role": "user", "content": "Hello"}],
        })
        assert response.status_code == 400

    def test_chat_rejects_invalid_temperature(self, client):
        """POST /chat —— temperature 超出范围返回 422"""
        response = client.post("/chat", json={
            "model": "deepseek",
            "messages": [{"role": "user", "content": "Hello"}],
            "temperature": 99.0,  # 超出 0-2 范围
        })
        assert response.status_code == 422

    def test_chat_stream_returns_sse(self, client, sample_chat_request, mock_llm_client):
        """POST /chat/stream —— 返回 SSE 格式的流式数据"""
        response = client.post("/chat/stream", json=sample_chat_request)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")

        # 检查 SSE 格式
        content = response.text
        assert "data: " in content
        # 流式数据应该包含 token
        assert "token" in content
        # 应该有结束标记
        assert "[DONE]" in content

def test_stream_rejects_unknown_before_start(client, sample_chat_request):
    sample_chat_request["model"] = "unknown"
    assert client.post("/chat/stream", json=sample_chat_request).status_code == 400

def test_partial_stream_is_not_success(client, mock_llm_client, sample_chat_request, monkeypatch):
    async def fail(request):
        yield "第一段"
        raise RuntimeError("内部异常详情")
    monkeypatch.setattr(mock_llm_client, "chat_stream", fail)
    result = client.post("/chat/stream", json=sample_chat_request)
    assert result.status_code == 200
    assert "第一段" in result.text and "error" in result.text
    assert "[DONE]" not in result.text and "内部异常详情" not in result.text

def test_plain_chat_requires_plain_input(client, sample_chat_request):
    sample_chat_request["stream"] = True
    assert client.post("/chat", json=sample_chat_request).status_code == 400

@pytest.mark.parametrize("path", ["/chat", "/chat/stream"])
@pytest.mark.parametrize("msg", [
    {"role": "user", "content": "  \t "},
    {"role": "assistant", "content": "上一轮回答"},
    {"role": "system", "content": "规则"},
])
def test_no_model_call_without_question(client, monkeypatch, path, msg):
    # HTTP 头尚未发出，拒绝请求应早于任何模型调用。
    choose_model = MagicMock(side_effect=AssertionError("不能调用模型"))
    monkeypatch.setattr(get_llm_client(), "get_client", choose_model)
    result = client.post(path, json={"messages": [msg]})
    assert result.status_code == 422
    choose_model.assert_not_called()


def test_default_model_uses_configured_alias(client):
    models = client.get("/models").json()
    assert models["default"] == "demo"
    result = client.post("/chat", json={"messages": [{"role": "user", "content": "你好"}]})
    assert result.status_code == 200
    assert result.json()["model"] == "offline"


def test_demo_matches_stream(client, sample_chat_request):
    import json
    regular = client.post("/chat", json=sample_chat_request)
    stream = client.post("/chat/stream", json=sample_chat_request)
    assert regular.headers["X-Request-Id"] != stream.headers["X-Request-Id"]
    frames = [row[6:] for row in stream.text.splitlines() if row.startswith("data: ")]
    assert frames[-1] == "[DONE]"
    chunks = [json.loads(frame)["token"] for frame in frames[1:-1]]
    assert "".join(chunks) == regular.json()["content"] == "你好，离线示例！"
