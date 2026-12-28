"""两个离线适配器。输入来自固定样本，记录真实构造的请求，不会访问模型。"""

import json
from dataclasses import replace
from sys import float_info

from model_call import ModelResult


def chat(data, *, stop="stop", request_id="chat-1"):
    """构造一份 Chat 文本回执。用量均为示例值。"""
    return {
        "request_id": request_id,
        "usage": {"total_tokens": 51},
        "choices": [
            {
                "finish_reason": stop,
                "message": {"content": json.dumps(data, ensure_ascii=False)},
            }
        ],
    }


def responses(data, *, status="completed", request_id="responses-1"):
    """正文位于消息的 content 内。"""
    return {
        "request_id": request_id,
        "usage": {"total_tokens": 48},
        "status": status,
        "output": [
            {
                "type": "message",
                "content": [
                    {"type": "output_text", "text": json.dumps(data, ensure_ascii=False)}
                ],
            }
        ],
    }


class OfflineAdapter:
    def __init__(self, *events):
        self.events = iter(events)
        self.requests = []

    def generate(self, request, timeout):
        payload = self.encode(request)
        payload["temperature"] = request.options.temperature
        if request.options.top_p is not None:
            payload["top_p"] = request.options.top_p
        self.requests.append((payload, timeout))
        raw = next(self.events)  # 多发请求就让测试失败，不兜底返回成功。
        if isinstance(raw, TimeoutError):
            return ModelResult("network", error_code="timeout")
        if not isinstance(raw, dict):
            return ModelResult("invalid", error_code="malformed")
        usage = raw.get("usage")
        if usage is not None and not isinstance(usage, dict):
            return ModelResult(
                "invalid", error_code="malformed", request_id=raw.get("request_id")
            )
        info = {
            "request_id": raw.get("request_id"),
            "usage": (usage or {}).get("total_tokens"),
        }
        tokens = info["usage"]
        if tokens is not None and (type(tokens) is not int or tokens < 0):
            return ModelResult("invalid", error_code="malformed", request_id=info["request_id"])
        if "http_status" in raw:
            status = raw["http_status"]
            # 此处只接收已换算为秒的数值。缺省走本地退避，显式坏值不能进入等待函数。
            delay = raw.get("retry_after", 0)
            if (
                type(status) is not int
                or not 400 <= status < 600
                or type(delay) not in (int, float)
                or not 0 <= delay <= float_info.max
            ):
                return ModelResult("invalid", error_code="malformed", **info)
            kind = {401: "auth", 429: "rate_limited", 503: "overloaded"}.get(
                status, "http_error"
            )
            return ModelResult(str(status), error_code=kind, retry_after=delay, **info)
        try:
            result = self.decode(raw)
        except (KeyError, IndexError, AttributeError, TypeError):
            result = ModelResult("invalid", error_code="malformed")
        if not result.error_code and (
            not isinstance(result.text, str) or not result.text.strip()
        ):
            result = ModelResult(result.stop_reason, error_code="empty")
        return replace(result, **info)


class FakeDeepSeek(OfflineAdapter):
    def encode(self, request):
        return {
            "messages": [
                {"role": "system", "content": request.rules},
                {"role": "user", "content": request.task},
            ],
            "max_tokens": request.options.max_tokens,
        }

    def decode(self, raw):
        choice = raw["choices"][0]
        stop = choice["finish_reason"]
        message = choice["message"]
        if message.get("refusal") or stop == "content_filter":
            return ModelResult(stop, error_code="refusal")
        if (
            stop in ("tool_calls", "function_call")
            or message.get("tool_calls")
            or message.get("function_call") is not None
        ):
            return ModelResult(stop, error_code="tool_call")
        if stop != "stop":
            return ModelResult(
                stop, error_code="truncated" if stop == "length" else "incomplete"
            )
        return ModelResult(stop, text=message.get("content"))


class FakeOpenAIResponses(OfflineAdapter):
    def encode(self, request):
        return {
            "instructions": request.rules,
            "input": request.task,
            "max_output_tokens": request.options.max_tokens,
        }

    def decode(self, raw):
        status = raw["status"]
        if status != "completed":
            reason = (raw.get("incomplete_details") or {}).get("reason")
            return ModelResult(
                status,
                error_code="truncated" if reason == "max_output_tokens" else "incomplete",
            )
        text = []
        for item in raw["output"]:
            if item["type"] == "reasoning":
                continue
            if item["type"] != "message":
                return ModelResult(status, error_code="non_text")
            # 外层已结束的样本也可能混有未完成的消息，不能提交已读到的半份结果。
            if item.get("status", "completed") != "completed":
                return ModelResult(status, error_code="incomplete")
            for part in item["content"]:
                if part["type"] == "refusal":
                    return ModelResult(status, error_code="refusal")
                if part["type"] != "output_text":
                    return ModelResult(status, error_code="non_text")
                text.append(part["text"])
        return ModelResult(status, text="".join(text))
