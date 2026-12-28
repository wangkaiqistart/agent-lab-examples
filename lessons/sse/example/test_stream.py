import asyncio
import os
from unittest.mock import patch
import httpx
from main import proxy_llm_stream

async def check(tail, done):
    raw = ('data: {"choices":\r\ndata: [{"delta":{"content":"北京"}}]}\r\n\r\n' + tail)
    fake = httpx.MockTransport(lambda req: httpx.Response(200, text=raw))
    with patch.dict(os.environ, OPENAI_API_KEY="offline"):
        frames = [x async for x in proxy_llm_stream([], "local", fake)]
    assert "北京" in frames[0]
    assert ("[DONE]" in frames[-1]) == done
    assert ('"error"' in frames[-1]) != done
    assert sum('"done"' in frame for frame in frames) == int(done)

for ending in ["\n\n", "\r\n\r\n", "\r\r"]:
    asyncio.run(check("data: [DONE]" + ending, True))
for tail in ["", "data: [DONE]", "data: [DONE]\n", "data: [DONE]\r\n",
             'data: {"choices":[{"finish_reason":"length"}]}\n\ndata: [DONE]\n\n']:
    asyncio.run(check(tail, False))

from main import Query
for model, message in [(" ", {"role": "user", "content": "问"}), ("local", {}),
                       ("local", {"role": "user", "content": " "})]:
    try:
        Query(messages=[message], model=model)
    except ValueError:
        continue
    raise AssertionError("不合约定的请求进入代理")
print("正常终态和提前断流均已识别")
