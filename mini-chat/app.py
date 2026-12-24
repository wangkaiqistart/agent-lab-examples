"""本机教学服务。两个适配器只返回确定的演示内容，不接入上游模型。"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Annotated, Literal, Self
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Mini Chat")
ModelName = Literal["echo", "brief"]


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=500)


class Chat(BaseModel):
    """模型名和角色先过字段校验，最后一条必须来自用户。
    错误输入在发送响应头之前返回。"""

    model_config = ConfigDict(extra="forbid")
    model: ModelName = "echo"
    messages: list[Message] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def last_is_user(self) -> Self:
        if self.messages[-1].role != "user":
            raise ValueError("最后一条消息需要来自用户")
        return self


# 草稿只在当前进程内有效。所有操作在同一事件循环内完成，不跨 await 修改共享状态。
app.state.drafts = {}


def drafts(request: Request) -> dict[str, Chat]:
    return request.app.state.drafts


Store = Annotated[dict[str, Chat], Depends(drafts)]


def record(request_id: str, phase: str, **fields: str | int) -> None:
    row = {"request_id": request_id, "phase": phase, **fields}
    log.info(json.dumps(row, ensure_ascii=False))


@app.middleware("http")
async def assign_id(request: Request, call_next):
    request.state.request_id = uuid4().hex
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    record(request.state.request_id, "response_start", status=response.status_code)
    return response


@app.get("/health/live")
async def live():
    return {"alive": True}


@app.get("/health/ready")
async def ready():
    return {"ready": True, "mode": "local-demo"}


@app.get("/models")
async def models():
    return {"models": ["echo", "brief"]}


@app.post("/drafts", status_code=201)
async def save(chat: Chat, store: Store):
    key = uuid4().hex
    store[key] = chat
    return {"id": key}


@app.get("/drafts")
async def recent(store: Store, limit: int = Query(default=10, ge=1, le=50)):
    return {"ids": list(store)[-limit:]}


@app.get("/drafts/{key}")
async def fetch(key: str, store: Store) -> Chat:
    if key not in store:
        raise HTTPException(404, "草稿不存在")
    return store[key]


@app.put("/drafts/{key}")
async def update(key: str, chat: Chat, store: Store) -> Chat:
    if key not in store:
        raise HTTPException(404, "草稿不存在")
    store[key] = chat
    return chat


@app.delete("/drafts/{key}", status_code=204)
async def remove(key: str, store: Store):
    if store.pop(key, None) is None:
        raise HTTPException(404, "草稿不存在")
    return Response(status_code=204)


async def chunks(chat: Chat) -> AsyncIterator[str]:
    """普通接口和流式接口都消费这份异步数据，消除两次真实生成带来的随机差异。"""
    text = chat.messages[-1].content
    if chat.model == "brief":
        text = text[:8] + ("…" if len(text) > 8 else "")
    yield "回声：" if chat.model == "echo" else "摘录："
    await asyncio.sleep(0.02)  # 人为间隔只用于演示分段，不代表模型推理时间。
    yield text


@app.post("/chat")
async def chat_once(chat: Chat):
    try:
        answer = "".join([part async for part in chunks(chat)])
    except TimeoutError as exc:
        raise HTTPException(504, "回复超时") from exc
    return {"model": chat.model, "content": answer}


def event(name: str, **payload: str | int) -> str:
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return f"event: {name}\ndata: {data}\n\n"


async def events(chat: Chat, request_id: str) -> AsyncIterator[str]:
    """已输出首段之后发生超时，保留已有内容并发送错误帧。
    取消则继续向上抛出，避免伪造正常结束。"""
    sent = 0
    try:
        async for part in chunks(chat):
            sent += 1
            yield event("delta", seq=sent, text=part)
    except TimeoutError:
        record(request_id, "failed", sent=sent)
        yield event("failed", code="TIMEOUT", sent=sent)
    except asyncio.CancelledError:
        record(request_id, "cancelled", sent=sent)
        raise
    else:
        record(request_id, "done", sent=sent)
        yield event("done", sent=sent)


@app.post("/chat/stream")
async def chat_stream(chat: Chat, request: Request):
    return StreamingResponse(
        events(chat, request.state.request_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store"},
    )
