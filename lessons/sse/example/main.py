import json
import os
import httpx
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, ConfigDict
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

def event(kind, **data):
    obj = {"type": kind, **data}
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"

async def proxy_llm_stream(messages, model, transport=None):
    # 空行才结束一条事件。最后一行即使读到了 [DONE]，也要等到空行。
    try:
        async with httpx.AsyncClient(timeout=120, transport=transport) as client:
            async with client.stream(
                "POST", "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
                json={"model": model, "messages": messages, "stream": True},
            ) as response:
                response.raise_for_status()
                length, usage, data_lines = 0, {}, []
                has_text = False
                async for line in response.aiter_lines():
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
                    if "error" in chunk:
                        raise ValueError("上游报告失败")
                    usage = chunk.get("usage") or usage
                    choices = chunk.get("choices") or []
                    if choices:
                        choice = choices[0]
                        delta = choice.get("delta", {})
                        if (choice.get("finish_reason") not in (None, "stop")
                                or delta.get("refusal") or delta.get("tool_calls")):
                            raise ValueError("上游没有交付完整文本")
                        text = delta.get("content")
                        if text:
                            length += len(text)
                            has_text = has_text or bool(text.strip())
                            yield event("delta", content=text)
                yield event("error", message="上游提前结束")
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        yield event("error", message="上游请求或数据格式异常")

@app.post("/chat/stream")
async def chat_stream(query: Query):
    return StreamingResponse(
        proxy_llm_stream([m.model_dump() for m in query.messages], query.model),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
