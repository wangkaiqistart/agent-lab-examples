import json
import uuid
import structlog
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from app.models.schemas import ChatRequest, ChatResponse
from app.services.llm_client import get_llm_client, LLMClientError, ModelNotFoundError

logger = structlog.get_logger()
router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest, llm=Depends(get_llm_client)):
    if request.stream:
        raise HTTPException(400, "请使用 /chat/stream")
    try:
        result = await llm.chat(request)
        return ChatResponse(id="chat-" + uuid.uuid4().hex, **result)
    except ModelNotFoundError as exc:
        raise HTTPException(400, str(exc)) from None
    except LLMClientError:
        raise HTTPException(502, "模型请求失败") from None

def event(data):
    return "data: " + json.dumps(data, ensure_ascii=False) + "\n\n"

@router.post("/stream")
async def chat_stream(request: ChatRequest, llm=Depends(get_llm_client)):
    # 先检查模型，避免发出 HTTP 200 后才发现配置错误。
    try:
        _, name = llm.get_client(request.model)
    except ModelNotFoundError as exc:
        raise HTTPException(400, str(exc)) from None

    async def sse_generator():
        yield event({"model": name, "status": "started"})
        index = 0
        try:
            async for token in llm.chat_stream(request):
                index += 1  # 文本增量编号，不能当作计费用量。
                yield event({"token": token, "index": index})
        except Exception as exc:
            logger.error("stream.failed", error_type=type(exc).__name__)
            yield event({"error": "流式传输失败"})
            return
        # 适配器确认收到非空文本和 stop 后，浏览器才会收到完成标记。
        yield "data: [DONE]\n\n"
        logger.info("stream.completed", chunks=index, model=name)

    return StreamingResponse(sse_generator(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
