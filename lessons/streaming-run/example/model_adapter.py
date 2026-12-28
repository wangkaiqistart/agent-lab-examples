"""固定模型替身。先到空块，最后一个 usage 块里没有 choices。"""

import asyncio


async def sample(prompt):
    yield {"choices": [{"delta": {"content": ""}}]}
    for text in ("收到", "问题", "：", prompt):
        await asyncio.sleep(0.08)
        yield {"choices": [{"delta": {"content": text}}]}
    yield {"choices": [{"delta": {}, "finish_reason": "stop"}]}
    # 两个数字是演示回执，不能用来估算模型的真实用量。
    yield {"choices": [], "usage": {"input_tokens": 8, "output_tokens": 12}}


def normalize(chunk):
    choices = chunk.get("choices") or []
    if choices:
        if len(choices) != 1:
            raise ValueError("只接受单个候选")
        row = choices[0]
        delta = row.get("delta") or {}
        if (
            delta.get("refusal")
            or delta.get("tool_calls")
            or delta.get("function_call") is not None
        ):
            raise ValueError("本例只处理文本回复")
        content = delta.get("content")
        if content is not None and not isinstance(content, str):
            raise ValueError("文本类型错误")
        if content:
            yield "text.delta", content
        if (reason := row.get("finish_reason")) is not None:
            if not isinstance(reason, str) or not reason:
                raise ValueError("结束原因无效")
            yield "model.finished", reason
    if (usage := chunk.get("usage")) is not None:
        if not isinstance(usage, dict):
            raise ValueError("用量类型错误")
        yield "model.usage", usage
