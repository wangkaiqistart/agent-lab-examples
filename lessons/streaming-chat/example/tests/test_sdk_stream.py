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

def chunk(*choices, usage=None):
    item = dict(id="fixture-7", model="fixture", object="chat.completion.chunk",
                created=3, choices=list(choices), usage=usage)
    return "data: " + json.dumps(item, ensure_ascii=False) + "\n\n"


def choice(delta, reason=None):
    return dict(index=0, delta=delta, finish_reason=reason)


def test_usage_tail_does_not_replace_model_stop():
    tail = chunk(usage=dict(prompt_tokens=4, completion_tokens=3, total_tokens=7))
    prefix = frame("周五")
    stream = asyncio.run(request(prefix + frame("发版", "stop") + tail, streaming=True))
    rows = [x[6:] for x in stream.strip().split("\n\n")]
    assert rows[-1] == "[DONE]"
    assert [json.loads(x)["token"] for x in rows[1:-1]] == ["周五", "发版"]
    incomplete = asyncio.run(request(prefix + tail + "data: [DONE]\n\n", streaming=True))
    assert "周五" in incomplete and "missing_stop" in incomplete and "[DONE]" not in incomplete


@pytest.mark.parametrize(
    "tail, reason",
    [
        (frame(reason="stop") + frame("追加正文"), "after_stop"),
        (frame(reason="stop") + frame(reason="stop"), "after_stop"),
        (frame("截断在这里", "length"), "length"),
        (frame(reason="content_filter"), "content_filter"),
        (chunk(choice({"refusal": "拒绝原因"})), "refusal"),
        (chunk(choice({"function_call": {"name": "sample", "arguments": "{}"}})), "tool_calls"),
        (chunk(choice({"tool_calls": [{"index": 0, "id": "tool", "type": "function"}]})), "tool_calls"),
        (chunk(choice({}), choice({})), "invalid_choice"),
        ("data: {broken}\n\n", "upstream"),
    ],
)
def test_real_sdk_preserves_only_received_prefix(tail, reason):
    data = frame("已有文字") + tail + "data: [DONE]\n\n"
    result = asyncio.run(request(data, streaming=True))
    assert "已有文字" in result
    assert "拒绝原因" not in result and "追加正文" not in result
    assert "[DONE]" not in result
    error = json.loads(result.strip().split("\n\n")[-1][6:])
    assert error["error"] and error["reason"] == reason
    if reason == "length":
        assert "截断在这里" in result


@pytest.mark.parametrize("update", [
    {"refusal": "没有可用回答"},
    {"function_call": {"name": "example", "arguments": "{}"}},
    {"tool_calls": [{"id": "call", "type": "function", "function": {"name": "example", "arguments": "{}"}}]},
])
def test_non_streaming_refusals_and_tool_requests_are_not_answers(update):
    payload = {
        "id": "fixture-11", "object": "chat.completion", "created": 8, "model": "fixture",
        "choices": [{"finish_reason": "stop", "index": 0,
                     "message": {"role": "assistant", "content": "已有文字", **update}}],
    }
    with pytest.raises(HTTPException) as error:
        asyncio.run(request(payload, streaming=False))
    assert error.value.status_code == 502
    assert error.value.detail["error"] in ("refusal", "tool_calls")


@pytest.mark.parametrize("mode", ["cancel", "close"])
def test_response_released_after_interrupt(mode):
    # 保留 SDK 的逐字节解析。在首段后挂起本机传输，分别取消等待和关闭下游生成器。
    class Pending(httpx.AsyncByteStream):
        def __init__(self):
            self.waiting = asyncio.Event()
            self.closed = 0

        async def __aiter__(self):
            yield frame("已读首段").encode()
            self.waiting.set()
            await asyncio.Event().wait()

        async def aclose(self):
            self.closed += 1

    async def run():
        body = Pending()

        async def respond(req):
            assert req.url.host == "unit.invalid"
            return httpx.Response(200, stream=body, headers={"Content-Type": "text/event-stream"})

        agent = LLMClient()
        agent.clients["demo"] = AsyncOpenAI(
            api_key="offline", base_url="https://unit.invalid/v1", max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
        )
        question = ChatRequest(messages=[{"role": "user", "content": "排期"}])
        try:
            reader = (await chat_stream(question, agent)).body_iterator
            assert "started" in await anext(reader)
            assert "已读首段" in await anext(reader)
            if mode == "cancel":
                task = asyncio.create_task(anext(reader))
                await asyncio.wait_for(body.waiting.wait(), timeout=2)
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await asyncio.wait_for(task, timeout=2)
            else:
                await reader.aclose()
            # 先核对单次流已关闭，再关闭整个客户端，避免只靠全局清理通过。
            assert body.closed == 1
            with pytest.raises(StopAsyncIteration):
                await anext(reader)
        finally:
            await agent.close()

    asyncio.run(run())
