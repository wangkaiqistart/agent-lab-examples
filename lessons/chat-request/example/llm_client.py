"""只交付正常结束的文本。缺少用量时保留未知值。"""
import os
from dataclasses import dataclass

from openai import OpenAI


class ReplyError(ValueError):
    def __init__(self, kind, finish_reason=None):
        self.kind = kind
        self.finish_reason = finish_reason
        super().__init__(f"{kind} ({finish_reason})")


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    finish_reason: str


class LLMClient:
    def __init__(self, api_key, base_url, default_model):
        self.default_model = default_model
        # 只尝试一次，便于调用方自己控制重试预算。
        self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=20, max_retries=0)

    @staticmethod
    def _parse(reply):
        if not getattr(reply, "choices", None):
            raise ReplyError("empty_choices")
        first = reply.choices[0]
        reason = getattr(first, "finish_reason", None)
        msg = getattr(first, "message", None)
        if getattr(msg, "refusal", None):
            raise ReplyError("refusal", reason)
        if reason == "length":
            raise ReplyError("truncated", reason)
        if (reason in ("tool_calls", "function_call") or getattr(msg, "tool_calls", None)
                or getattr(msg, "function_call", None) is not None):
            raise ReplyError("tool_request", reason)
        if reason != "stop":
            raise ReplyError("incomplete", reason)
        content = getattr(msg, "content", None)
        if not isinstance(content, str) or not content.strip():
            raise ReplyError("empty_text", reason)
        usage = getattr(reply, "usage", None)
        return LLMResponse(
            content, reply.model,
            getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None),
            getattr(usage, "total_tokens", None),
            reason,
        )

    def chat_with_history(self, messages, model=None, temperature=None, max_tokens=None):
        # 参数未指定时就不传，避免把无效参数带到另一个端点。
        options = {"temperature": temperature, "max_tokens": max_tokens}
        reply = self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            **{name: value for name, value in options.items() if value is not None},
        )
        return self._parse(reply)

    def chat(self, user_message, system_prompt="只引用已提供的订单号。", **options):
        history = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        return self.chat_with_history(history, **options)


if __name__ == "__main__":
    if os.getenv("USE_LIVE_MODEL") != "1":
        print("未启用在线调用。运行 python test_client.py 验证离线回执。")
        raise SystemExit(0)

    llm = LLMClient(
        os.environ["DEEPSEEK_API_KEY"], "https://api.deepseek.com", os.environ["LLM_MODEL"]
    )
    rule, question = "只引用已提供的订单号。", "我的订单编号是 A7"
    first = llm.chat(question, system_prompt=rule)
    second = llm.chat_with_history([
        {"role": "system", "content": rule},
        {"role": "user", "content": question},
        {"role": "assistant", "content": first.content},
        {"role": "user", "content": "我刚才说的是哪笔订单？"},
    ])
    for answer in (first, second):
        print(answer.model, answer.finish_reason, answer.content, answer.total_tokens)
