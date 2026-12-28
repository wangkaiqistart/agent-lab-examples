import asyncio
from functools import lru_cache
from openai import APIError, AsyncOpenAI
from app.config import get_settings

DEMO = ("你好", "，", "离线示例！")

class LLMClientError(Exception):
    """只把内部定义的原因码交给路由。"""
    def __init__(self, reason="upstream"):
        self.reason = reason
        super().__init__(reason)

class ModelNotFoundError(LLMClientError):
    pass

def text_from(message):
    if message is None:
        raise LLMClientError("invalid_message")
    if getattr(message, "refusal", None):
        raise LLMClientError("refusal")
    if getattr(message, "tool_calls", None) or getattr(message, "function_call", None) is not None:
        raise LLMClientError("tool_calls")
    value = getattr(message, "content", None)
    if value is None:
        return ""  # 分段响应可能只携带角色、结束原因或用量。
    if not isinstance(value, str):
        raise LLMClientError("invalid_message")
    return value

def only_choice(choices):
    if not choices or len(choices) != 1 or getattr(choices[0], "index", 0) != 0:
        raise LLMClientError("invalid_choice")
    return choices[0]

def check_end(reason, has_text):
    if reason != "stop":
        known = ("length", "content_filter", "tool_calls", "function_call")
        raise LLMClientError(reason if reason in known else "missing_stop")
    if not has_text:
        raise LLMClientError("empty")

class LLMClient:
    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.models = {row["id"]: row for row in self.settings.available_models}
        self.clients = {}
        for alias in self.models:
            if alias != "demo":
                secret = getattr(self.settings, alias + "_api_key")
                self.clients[alias] = AsyncOpenAI(
                    api_key=secret.get_secret_value().strip(),
                    base_url=getattr(self.settings, alias + "_base_url").strip(),
                    timeout=self.settings.request_timeout, max_retries=1,
                )

    @property
    def default(self):
        return next(iter(self.models), "none")

    def get_available_models(self):
        return [row.copy() for row in self.models.values()]

    def get_client(self, model_id):
        alias = self.default if model_id is None else model_id
        if alias not in self.models or (alias != "demo" and alias not in self.clients):
            raise ModelNotFoundError("unknown_model")
        return self.clients.get(alias), self.models[alias]["name"]

    def arguments(self, request, model):
        alias = self.default if request.model is None else request.model
        budget = "max_completion_tokens" if alias == "openai" else "max_tokens"
        return {"model": model, "messages": [m.model_dump() for m in request.messages],
                budget: request.max_tokens, "temperature": request.temperature}

    async def chat(self, request):
        client, model = self.get_client(request.model)
        if client is None:
            return dict(model=model, content="".join(DEMO), usage={})
        try:
            result = await client.chat.completions.create(**self.arguments(request, model))
            choice = only_choice(result.choices)
            text = text_from(choice.message)
            check_end(choice.finish_reason, bool(text.strip()))
            usage = result.usage.model_dump() if result.usage else {}
            return dict(content=text, model=result.model, usage=usage)
        except (APIError, ValueError, AttributeError, TypeError) as exc:
            raise LLMClientError("upstream") from exc

    async def chat_stream(self, request):
        """只有合法终态和有效正文同时出现，才让路由正常结束迭代。"""
        client, model = self.get_client(request.model)
        if client is None:
            for part in DEMO:
                await asyncio.sleep(0.08)  # 只方便观察增量，不代表推理速度。
                yield part
            return
        end, has_text = None, False
        try:
            source = await client.chat.completions.create(**self.arguments(request, model), stream=True)
            async with source:
                async for chunk in source:
                    if chunk.choices == []:
                        continue  # 例如只有用量的尾帧，不用它代替 stop。
                    if end is not None:
                        raise LLMClientError("after_stop")
                    choice = only_choice(chunk.choices)
                    end = choice.finish_reason
                    if end not in (None, "stop", "length"):
                        check_end(end, has_text)
                    part = text_from(choice.delta)
                    if part:
                        has_text = has_text or bool(part.strip())
                        yield part
                    if end == "length":
                        raise LLMClientError("length")
            check_end(end, has_text)
        except (APIError, ValueError, AttributeError, TypeError) as exc:
            raise LLMClientError("upstream") from exc

    async def close(self):
        for client in self.clients.values():
            await client.close()

@lru_cache
def get_llm_client():
    return LLMClient()
