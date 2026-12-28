"""真实 SDK 解析本地 HTTP 回包。只有内存传输，不读取在线密钥。"""

import asyncio
import json

import httpx
import pytest
from openai import AsyncOpenAI

from app.models.schemas import ChatRequest
from app.routers.chat import chat, chat_stream
from app.services.llm_client import LLMClient
from fastapi import HTTPException


def frame(text=None, reason=None):
    item = {
        "id": "demo-1",
        "model": "fixture",
        "object": "chat.completion.chunk",
        "created": 1,
        "choices": [
            {"index": 0, "delta": {"content": text} if text else {}, "finish_reason": reason}
        ],
    }
    return "data: " + json.dumps(item, ensure_ascii=False) + "\n\n"


async def request(payload, streaming):
    async def respond(req):
        assert req.url.host == "unit.invalid"
        assert json.loads(req.content).get("stream", False) is streaming
        if streaming:
            return httpx.Response(200, text=payload, headers={"Content-Type": "text/event-stream"})
        return httpx.Response(200, json=payload)

    sdk = AsyncOpenAI(
        api_key="offline",
        base_url="https://unit.invalid/v1",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
        max_retries=0,
    )
    agent = LLMClient()
    agent.clients["demo"] = sdk
    query = ChatRequest(model="demo", messages=[{"role": "user", "content": "查进度"}])
    try:
        if streaming:
            result = await chat_stream(query, agent)
            return "".join([item async for item in result.body_iterator])
        return await chat(query, agent)
    finally:
        await agent.close()


@pytest.mark.parametrize(
    "payload, ok",
    [
        (frame("已发货") + frame(reason="stop") + "data: [DONE]\n\n", True),
        (frame("只返回一半"), False),
        ("", False),
        (frame("   ") + frame(reason="stop"), False),
        (frame("只返回一半") + frame(reason="length") + "data: [DONE]\n\n", False),
        (frame("一段") + "data: [DONE]\n\n", False),
    ],
)
def test_actual_sdk_decodes_events_before_completion(payload, ok):
    text = asyncio.run(request(payload, streaming=True))
    assert ("data: [DONE]" in text) is ok
    assert ('"error"' in text) is not ok
    if "只返回一半" in payload:
        assert "只返回一半" in text


@pytest.mark.parametrize(
    "text, reason, ok",
    [("确定", "stop", True), ("", "stop", False), ("  ", "stop", False), ("半句", "length", False)],
)
def test_non_streaming_shares_the_same_completion_rule(text, reason, ok):
    payload = {
        "id": "demo-2",
        "model": "fixture",
        "object": "chat.completion",
        "created": 2,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": reason,
            }
        ],
    }
    if ok:
        assert asyncio.run(request(payload, streaming=False)).content == text
    else:
        with pytest.raises(HTTPException) as error:
            asyncio.run(request(payload, streaming=False))
        assert error.value.status_code == 502
