import json
import os
import asyncio
from pathlib import Path
import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field, ConfigDict, model_validator
from typing import Literal

app = FastAPI()

class Message(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)

class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    messages: list[Message] = Field(min_length=1)
    model: str = Field(min_length=1)

    @model_validator(mode="after")
    def check_last(self):
        if self.messages[-1].role != "user":
            raise ValueError("末条应为用户问题")
        return self


def event(kind, **data):
    obj = {"type": kind, **data}
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"

async def sse_lines(response):
    # CR 和 LF 不会藏在多字节字符里。跨包保留半行，CRLF 只算一次换行。
    line = bytearray()
    after_cr, first = False, True
    async for block in response.aiter_bytes():
        for byte in block:
            if after_cr and byte == 10:
                after_cr = False
                continue
            after_cr = byte == 13
            if after_cr or byte == 10:
                yield line.decode("utf-8-sig" if first else "utf-8")
                line.clear()
                first = False
            else:
                line.append(byte)
    # 未收齐换行的末尾不能当作空行。检查残留字节，截断的汉字也要报错。
    line.decode("utf-8")


async def proxy_llm_stream(messages, model, transport=None):
    # 空行才结束一条事件。最后一行即使读到了 [DONE]，也要等到空行。
    try:
        async with httpx.AsyncClient(timeout=30, transport=transport) as client:
            async with client.stream(
                "POST", "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
                json={"model": model, "messages": messages, "stream": True},
            ) as response:
                response.raise_for_status()
                length, usage, data_lines = 0, None, []
                has_text = stopped = False
                async for line in sse_lines(response):
                    if line:
                        if line.startswith("data:"):
                            data_lines.append(line[5:].removeprefix(" "))
                        elif line == "data":
                            data_lines.append("")
                        continue
                    if not data_lines:
                        continue
                    data = "\n".join(data_lines)
                    data_lines.clear()
                    if data == "[DONE]":
                        if not has_text:
                            raise ValueError("没有收到正文")
                        yield event("done", content_length=length, usage=usage)
                        yield "data: [DONE]\n\n"
                        return
                    chunk = json.loads(data)
                    if not isinstance(chunk, dict) or "error" in chunk:
                        raise ValueError("上游报告失败")
                    if chunk.get("usage") is not None:
                        usage = chunk["usage"]
                        if not isinstance(usage, dict):
                            raise ValueError("用量格式异常")
                    choices = chunk.get("choices", [])
                    if not isinstance(choices, list):
                        raise ValueError("分段格式异常")
                    if choices:
                        if stopped or len(choices) != 1:
                            raise ValueError("只接受一条连续的回答")
                        choice = choices[0]
                        delta = choice.get("delta", {})
                        if (choice.get("finish_reason") not in (None, "stop")
                                or delta.get("refusal") or delta.get("tool_calls")
                                or delta.get("function_call") is not None):
                            raise ValueError("上游没有交付完整文本")
                        stopped = choice.get("finish_reason") == "stop"
                        text = delta.get("content")
                        if text is not None and not isinstance(text, str):
                            raise ValueError("增量必须是文本")
                        if text:
                            length += len(text)
                            has_text = has_text or bool(text.strip())
                            yield event("delta", content=text)
                yield event("error", message="上游提前结束")
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        yield event("error", message="上游请求或数据格式异常")

async def replay(query):
    # 默认走本地路径，分段不等同于真实模型的 Token。
    text = "回声：" + query.messages[-1].content
    for char in text:
        yield event("delta", content=char)
        await asyncio.sleep(0.1)
    yield event("done", content_length=len(text), usage=None)
    yield "data: [DONE]\n\n"


@app.post("/chat/stream")
async def chat_stream(query: Query):
    stream = replay(query)
    if os.getenv("USE_LIVE_MODEL") == "1":
        stream = proxy_llm_stream([m.model_dump() for m in query.messages], query.model)
    return StreamingResponse(stream, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/")
def page():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/client.mjs")
def script():
    return FileResponse(Path(__file__).with_name("client.mjs"), media_type="text/javascript")
