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
        row = choices[0]
        if delta := (row.get("delta") or {}).get("content"):
            yield "text.delta", delta
        if reason := row.get("finish_reason"):
            yield "model.finished", reason
    if chunk.get("usage") is not None:
        yield "model.usage", chunk["usage"]
