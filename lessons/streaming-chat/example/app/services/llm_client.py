from functools import lru_cache
from openai import AsyncOpenAI, APIError
from app.config import get_settings

class LLMClientError(Exception):
    """上游不可用或响应不完整。"""

class ModelNotFoundError(LLMClientError):
    """请求的模型没有配置。"""

class LLMClient:
    def __init__(self):
        self.settings = get_settings()
        self.models = {m["id"]: m for m in self.settings.available_models}
        self.clients = {}
        for name in self.models:
            if name != "demo":
                self.clients[name] = AsyncOpenAI(
                    api_key=getattr(self.settings, f"{name}_api_key").get_secret_value(),
                    base_url=getattr(self.settings, f"{name}_base_url"),
                    timeout=self.settings.request_timeout, max_retries=1,
                )

    def get_available_models(self):
        return list(self.models.values())

    def get_client(self, model_id):
        if model_id is None:
            model_id = next(iter(self.models), None)
        if model_id not in self.models:
            raise ModelNotFoundError("模型未配置，请先检查 /models")
        return self.clients.get(model_id), self.models[model_id]["name"]

    def arguments(self, request, model):
        return {"model": model,
                "messages": [item.model_dump() for item in request.messages],
                "temperature": request.temperature, "max_tokens": request.max_tokens}

    async def chat(self, request):
        client, name = self.get_client(request.model)
        if client is None:
            return {"model": name, "content": "你好，离线示例！", "usage": {}}
        try:
            answer = await client.chat.completions.create(**self.arguments(request, name))
            choice = answer.choices[0] if answer.choices else None
            if not choice or choice.finish_reason != "stop":
                raise LLMClientError("模型没有正常结束")
            text = self._text(choice.message)
            if not text.strip():
                raise LLMClientError("模型没有返回文本")
            return {"model": answer.model, "content": text,
                    "usage": answer.usage.model_dump() if answer.usage else {}}
        except APIError as exc:
            raise LLMClientError("模型服务调用失败") from exc

    @staticmethod
    def _text(message):
        # 本接口只传递普通文本，拒绝信息和工具请求不能当作回答。
        if getattr(message, "refusal", None) or getattr(message, "tool_calls", None):
            raise LLMClientError("上游返回了非文本消息")
        text = getattr(message, "content", None)
        if text is not None and not isinstance(text, str):
            raise LLMClientError("上游没有返回文本")
        return text or ""

    async def chat_stream(self, request):
        client, name = self.get_client(request.model)
        if client is None:
            for text in ("你好", "，", "离线示例！"):
                yield text
            return
        try:
            stream = await client.chat.completions.create(
                **self.arguments(request, name), stream=True
            )
            stopped = has_text = False
            async with stream:
                async for chunk in stream:
                    if not chunk.choices:
                        continue  # 例如只带用量的尾帧。
                    choice = chunk.choices[0]
                    if stopped or choice.finish_reason not in (None, "stop"):
                        raise LLMClientError("上游回复不完整")
                    text = self._text(choice.delta)
                    if text:
                        has_text = has_text or bool(text.strip())
                        yield text
                    stopped = choice.finish_reason == "stop"
            # 连接关闭只能证明没有更多字节，不能证明模型答完了。
            if not stopped or not has_text:
                raise LLMClientError("回复为空或缺少结束帧")
        except APIError as exc:
            raise LLMClientError("上游传输中断") from exc

    async def close(self):
        for client in self.clients.values():
            await client.close()

@lru_cache
def get_llm_client():
    return LLMClient()
