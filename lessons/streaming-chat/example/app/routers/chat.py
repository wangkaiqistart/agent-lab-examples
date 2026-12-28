import asyncio
import json
from contextlib import aclosing
from uuid import uuid4
import structlog
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from app.models.schemas import ChatError, ChatRequest, ChatResponse
from app.services.llm_client import LLMClientError, ModelNotFoundError, get_llm_client

router = APIRouter(prefix="/chat")
log = structlog.get_logger("chat")

def reject_alias():
    raise HTTPException(400, "模型未配置，请按 /models 返回的别名选择")

@router.post("")
async def chat(request: ChatRequest, llm=Depends(get_llm_client)) -> ChatResponse:
    if request.stream:
        raise HTTPException(400, "逐段响应请调用 /chat/stream")
    try:
        result = await llm.chat(request)
    except ModelNotFoundError:
        reject_alias()
    except LLMClientError as exc:
        log.error("chat.failed", reason=exc.reason)
        detail = ChatError(error=exc.reason, message="未取得完整回复")
        raise HTTPException(502, detail.model_dump(exclude_none=True)) from None
    return ChatResponse(id="chat-" + uuid4().hex, **result)

def event(**fields):
    return "data: " + json.dumps(fields, ensure_ascii=False) + "\n\n"

@router.post("/stream")
async def chat_stream(request: ChatRequest, llm=Depends(get_llm_client)):
    try:
        _, name = llm.get_client(request.model)
    except ModelNotFoundError:
        reject_alias()

    async def frames():
        count = 0
        visible = False
        try:
            yield event(model=name, status="started")
            # 下游主动关闭生成器时，立即通知上游释放响应。
            async with aclosing(llm.chat_stream(request)) as parts:
                async for token in parts:
                    count += 1
                    visible = visible or bool(token.strip())
                    yield event(token=token, index=count)
            if not visible:
                raise LLMClientError("empty")
        except (asyncio.CancelledError, GeneratorExit):
            log.warning("stream.cancelled", chunks=count)
            raise
        except Exception as exc:
            reason = exc.reason if isinstance(exc, LLMClientError) else "upstream"
            log.error("stream.failed", reason=reason, chunks=count)
            yield event(error="流式传输失败", reason=reason)
            return
        log.info("stream.completed", chunks=count)
        yield "data: [DONE]\n\n"

    return StreamingResponse(frames(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
