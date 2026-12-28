import json
import logging
from types import SimpleNamespace as Row
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.services.llm_client import get_llm_client

def events(response):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text.endswith("\n\n")
    result = []
    for frame in response.text[:-2].split("\n\n"):
        assert frame.startswith("data: ")
        body = frame.removeprefix("data: ")
        result.append(body if body == "[DONE]" else json.loads(body))
    return result

@pytest.mark.parametrize("reason, text, success", [
    ("stop", "完整回答", True), ("length", "只答了一半", False),
    (None, "提前断流", False), ("stop", "  ", False),
    ("content_filter", "待确认", False), ("tool_calls", "待确认", False),
])
def test_provider_end_state(client, monkeypatch, sample_chat_request, reason, text, success):
    # 从供应商结构开始，留着适配器和两条路由，让它们各自判断同一份答案。
    answer = Row(content=text)
    plain = Row(model="fixture", choices=[Row(message=answer, finish_reason=reason)], usage=None)
    stream = MagicMock()
    stream.__aenter__.return_value = stream
    parts = [Row(choices=[Row(delta=answer, finish_reason=None)])]
    if reason is not None:
        parts.append(Row(choices=[Row(delta=Row(content=None), finish_reason=reason)]))
    stream.__aiter__.return_value = [*parts, Row(choices=[])]
    create = AsyncMock(side_effect=[plain, stream])
    adapter = Row(chat=Row(completions=Row(create=create)))
    monkeypatch.setattr(get_llm_client(), "get_client", lambda _: (adapter, "fixture"))
    normal = client.post("/chat", json=sample_chat_request)
    sequence = events(client.post("/chat/stream", json=sample_chat_request))
    assert create.await_count == 2 and stream.__aexit__.await_count == 1
    assert normal.status_code == (200 if success else 502)
    assert sequence[0] == {"model": "fixture", "status": "started"}
    assert sequence[1] == {"token": text, "index": 1}
    if success:
        assert normal.json()["content"] == text
        assert sequence[2:] == ["[DONE]"] and all("error" not in row for row in sequence)
    else:
        assert "[DONE]" not in sequence and sequence[-1]["error"]
        code = reason if reason and reason != "stop" else ("empty" if reason else "missing_stop")
        assert sequence[-1]["reason"] == normal.json()["detail"]["error"] == code

class TestChat:
    def test_chat_returns_response(self, client, mock_llm_client, mock_llm_response, sample_chat_request):
        normal = client.post("/chat", json=sample_chat_request)
        assert normal.status_code == 200
        row = normal.json()
        assert row["id"].startswith("chat-") and row["created_at"]
        assert row["model"] == "deepseek-chat"
        assert row["content"] == mock_llm_response["content"]
        assert row["usage"] == mock_llm_response["usage"] and row["usage"]["total_tokens"] == 25
        mock_llm_client.chat.assert_awaited_once()

    @pytest.mark.parametrize("alias", ["deepseek", "demo"])
    def test_chat_rejects_empty_messages(self, client, alias):
        rejected = client.post("/chat", json=dict(model=alias, messages=[]))
        assert rejected.status_code == 422

    def test_chat_rejects_invalid_model(self, client, sample_chat_request):
        bad = dict(sample_chat_request, model="nonexistent-model")
        assert client.post("/chat", json=bad).status_code == 400

    @pytest.mark.parametrize("value", [99.0, -0.01, True, "0.7"])
    def test_chat_rejects_invalid_temperature(self, client, mock_llm_client, value, sample_chat_request):
        payload = dict(sample_chat_request, temperature=value)
        rejected = client.post("/chat", json=payload)
        assert rejected.status_code == 422
        mock_llm_client.chat.assert_not_called()

    def test_chat_stream_returns_sse(self, client, mock_llm_client, sample_chat_request):
        stream = client.post("/chat/stream", json=sample_chat_request)
        assert stream.headers["cache-control"] == "no-store"
        frames = events(stream)
        assert frames[0] == dict(status="started", model="offline")
        assert frames[1:-1] == [dict(index=i, token=s) for i, s in enumerate(("你好", "，", "离线示例！"), 1)]
        assert frames[-1] == "[DONE]"

def test_stream_rejects_unknown_before_start(client, sample_chat_request):
    denied = client.post("/chat/stream", json=dict(sample_chat_request, model="unknown"))
    assert denied.status_code == 400 and "text/event-stream" not in denied.headers["content-type"]

def test_partial_stream_is_not_success(client, mock_llm_client, sample_chat_request, monkeypatch):
    async def broken(request):
        yield "第一段"
        raise RuntimeError("内部异常详情")
    monkeypatch.setattr(mock_llm_client, "chat_stream", broken)
    result = client.post("/chat/stream", json=sample_chat_request)
    rows = events(result)
    assert rows[1] == {"index": 1, "token": "第一段"}
    assert rows[-1]["error"] and rows[-1]["reason"] == "upstream"
    assert "[DONE]" not in result.text and "内部异常详情" not in result.text

def test_plain_chat_requires_plain_input(client, sample_chat_request):
    assert client.post("/chat", json=dict(sample_chat_request, stream=True)).status_code == 400

@pytest.mark.parametrize("path", ["/chat", "/chat/stream"])
@pytest.mark.parametrize("msg", [
    dict(role="user", content="  \t "), dict(role="assistant", content="上一轮回答"),
    dict(role="system", content="规则"), dict(role="other", content="任意角色"),
])
def test_no_model_call_without_question(client, monkeypatch, path, msg):
    choose = MagicMock(side_effect=AssertionError("无效请求不应进入模型选择"))
    monkeypatch.setattr(get_llm_client(), "get_client", choose)
    assert client.post(path, json={"messages": [msg]}).status_code == 422
    choose.assert_not_called()

def test_default_model_uses_configured_alias(client):
    catalog = client.get("/models").json()
    assert catalog["default"] == "demo"
    reply = client.post("/chat", json={"messages": [dict(role="user", content="谁值班")]})
    assert reply.status_code == 200 and reply.json()["model"] == "offline"

def test_demo_matches_stream(client, sample_chat_request):
    normal = client.post("/chat", json=sample_chat_request)
    parts = client.post("/chat/stream", json=sample_chat_request)
    assert normal.headers["X-Request-ID"] != parts.headers["X-Request-ID"]
    frames = events(parts)
    assert frames[-1] == "[DONE]"
    assert "".join(r["token"] for r in frames[1:-1]) == normal.json()["content"] == "你好，离线示例！"

@pytest.mark.parametrize("fields", [
    {"max_tokens": 0}, {"max_tokens": 16385}, {"max_tokens": True},
    {"messages": [dict(role="user", content="题目")] * 51}, {"stream": "false"}, {"temperatur": 1},
])
def test_invalid_input_boundaries(client, sample_chat_request, fields):
    for path in ("/chat", "/chat/stream"):
        assert client.post(path, json={**sample_chat_request, **fields}).status_code == 422

def test_keep_indentation_and_history(client, mock_llm_client):
    messages = [dict(role="assistant", content="上次的排期"), dict(role="user", content="    新排期\n")]
    result = client.post("/chat", json=dict(messages=messages, temperature=0, max_tokens=1))
    assert result.status_code == 200
    assert mock_llm_client.chat.await_args.args[0].messages[-1].content == messages[-1]["content"]

@pytest.mark.parametrize("tokens", [[], [" ", "\n"]])
def test_empty_stream_at_route(client, monkeypatch, sample_chat_request, tokens):
    async def empty(request):
        for token in tokens:
            yield token

    monkeypatch.setattr(get_llm_client(), "chat_stream", empty)
    rows = events(client.post("/chat/stream", json=sample_chat_request))
    assert rows[-1]["error"] and rows[-1]["reason"] == "empty"
    assert "[DONE]" not in rows

def test_stream_logs_match_request_without_body(client, monkeypatch, caplog):
    async def broken(request):
        yield "不可写入日志的回答"
        raise RuntimeError("不可写入日志的内部信息")

    caplog.set_level(logging.INFO)
    payload = dict(messages=[dict(role="user", content="不可写入日志的消息")])
    ok = client.post("/chat/stream", json=payload)
    monkeypatch.setattr(get_llm_client(), "chat_stream", broken)
    bad = client.post("/chat/stream", json=payload)
    assert "不可写入日志" not in caplog.text
    assert ok.headers["X-Request-ID"] != bad.headers["X-Request-ID"]
    for response, end, count in [(ok, "stream.completed", 3), (bad, "stream.failed", 1)]:
        rows = [s for s in caplog.messages if response.headers["X-Request-ID"] in s]
        header, = [s for s in rows if "response.headers_ready" in s]
        terminal, = [s for s in rows if "stream." in s]
        assert "elapsed_ms=" in header and "status=200" in header
        assert end in terminal and f"chunks={count}" in terminal
        if response is bad:
            assert "reason=upstream" in terminal
