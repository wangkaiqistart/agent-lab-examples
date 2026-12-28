"""仅接收完整文本的对话客户端。"""
import os
from dataclasses import dataclass

from openai import OpenAI


class ReplyError(ValueError):
    def __init__(self, kind, finish_reason=None):
        self.kind = kind
        self.finish_reason = finish_reason
        super().__init__(f"{kind} ({finish_reason})")


@dataclass
class LLMResponse:
    """LLM 调用结果"""
    content: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None

class LLMClient:
    """统一的 LLM 调用客户端——支持多模型切换"""

    def __init__(self, api_key: str, base_url: str, default_model: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.default_model = default_model

    @staticmethod
    def _text(response):
        # 计费用量可以缺失，文本的结束状态必须明确。
        if not response.choices:
            raise ReplyError("empty_choices")
        choice = response.choices[0]
        reason = choice.finish_reason
        message = choice.message
        if getattr(message, "refusal", None):
            raise ReplyError("refusal", reason)
        if reason == "length":
            raise ReplyError("truncated", reason)
        if getattr(message, "tool_calls", None) or reason == "tool_calls":
            raise ReplyError("tool_request", reason)
        if reason != "stop":
            raise ReplyError("incomplete", reason)
        if not isinstance(message.content, str) or not message.content.strip():
            raise ReplyError("empty_text", reason)
        return message.content

    def chat(
        self,
        user_message: str,
        system_prompt: str = "你是一个有帮助的助手",
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> LLMResponse:
        """发送单轮对话"""
        response = self.client.chat.completions.create(
            model=model or self.default_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )

        usage = response.usage
        return LLMResponse(
            content=self._text(response),
            model=response.model,
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
            total_tokens=usage.total_tokens if usage else None,
        )

    def chat_with_history(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
    ) -> LLMResponse:
        """发送多轮对话（messages 里包含完整历史）"""
        response = self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
        )

        usage = response.usage
        return LLMResponse(
            content=self._text(response),
            model=response.model,
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
            total_tokens=usage.total_tokens if usage else None,
        )

# ===== 使用示例 =====
if __name__ == "__main__":
    if os.getenv("USE_LIVE_MODEL") != "1":
        print("未启用在线调用。运行 python test_client.py 验证离线回执。")
        raise SystemExit(0)
    # 在线示例限定为这个地址，需提供该服务可用的模型名。
    llm = LLMClient(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com",
        default_model=os.environ["LLM_MODEL"],
    )

    # 单轮对话
    resp = llm.chat("用 Python 写一个斐波那契数列函数")
    print(f"回答: {resp.content[:200]}...")
    print(f"消耗 Token: {resp.total_tokens}")

    # 多轮对话
    history = [
        {"role": "system", "content": "你是 Python 导师"},
        {"role": "user", "content": "什么是装饰器？"},
    ]
    resp = llm.chat_with_history(history)
    print(f"\n回答: {resp.content[:200]}...")
