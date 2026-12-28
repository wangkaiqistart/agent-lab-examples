import asyncio
import os
from unittest.mock import patch
import httpx
from main import proxy_llm_stream, Query, replay

async def check(tail, done):
    raw = ('data: {"choices":\r\ndata: [{"delta":{"content":"北京"}}]}\r\n\r\n' + tail)
    fake = httpx.MockTransport(lambda req: httpx.Response(200, text=raw))
    with patch.dict(os.environ, OPENAI_API_KEY="offline"):
        frames = [x async for x in proxy_llm_stream([], "local", fake)]
    assert "北京" in frames[0] and all("多出" not in f for f in frames)
    assert all(x.endswith("\n\n") for x in frames)
    if "total_tokens" in tail:
        assert '"total_tokens": 9' in frames[-2]
    assert ("[DONE]" in frames[-1]) == done
    assert ('"error"' in frames[-1]) != done
    assert sum('"done"' in frame for frame in frames) == int(done)

asyncio.run(check('data: {"choices":[],"usage":{"total_tokens":9}}\n\ndata: [DONE]\n\n', True))
for ending in ["\n\n", "\r\n\r\n", "\r\r"]:
    asyncio.run(check("data: [DONE]" + ending, True))
for tail in ['data: {"error": "busy"}\n\ndata: [DONE]\n\n', "", "data: [DONE]", "data: [DONE]\n", "data: [DONE]\r\n",
             'data: {"choices":[{"finish_reason":"length"}]}\n\ndata: [DONE]\n\n']:
    asyncio.run(check(tail, False))

stop = 'data: {"choices":[{"finish_reason":"stop"}]}\n\n'
end = "data: [DONE]\n\n"
asyncio.run(check(stop + 'data: {"choices":[],"usage":{"total_tokens":9}}\n\n' + end, True))
for invalid in [stop + stop, stop + 'data: {"choices":[{"delta":{"content":"多出"}}]}\n\n',
                'data: {"choices":[{"delta":{"function_call":{}}}]}\n\n']:
    asyncio.run(check(invalid + end, False))

class Blocks(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks = chunks

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk

async def receive(*chunks):
    fake = httpx.MockTransport(lambda req: httpx.Response(200, stream=Blocks(chunks)))
    with patch.dict(os.environ, OPENAI_API_KEY="offline"):
        return [x async for x in proxy_llm_stream([], "local", fake)]

async def check_bytes():
    good = 'data: {"choices":[{"delta":{"content":"北京"}}]}\r\n\r\n'.encode()
    end = b"data: [DONE]\r\n\r\n"
    wire = good + end
    for cut in range(len(wire) + 1):
        frames = await receive(wire[:cut], wire[cut:])
        assert len(frames) == 3 and "北京" in frames[0] and "[DONE]" in frames[-1]
    # 坏字节前的完整事件照常显示，随后只能发出错误。
    broken = good.replace("北京".encode(), b"\xff")
    for blocks in [(good, broken, end), (good + broken + end,), (good, b"data: \xe5")]:
        frames = await receive(*blocks)
        assert len(frames) == 2 and "北京" in frames[0] and '"error"' in frames[1]
        assert not any("�" in f or "[DONE]" in f for f in frames)

asyncio.run(check_bytes())

async def local():
    query = Query(messages=[{"role": "user", "content": "🚚"}], model="local")
    frames = [x async for x in replay(query)]
    assert all(x.endswith("\n\n") for x in frames)
    assert len(frames) == 6 and '"content_length": 4' in frames[-2]
    assert frames[-1] == "data: [DONE]\n\n"

asyncio.run(local())
for model, message in [(" ", {"role": "user", "content": "问"}), ("local", {}), ("local", {"role": "assistant", "content": "答"}),
                       ("local", {"role": "user", "content": " "})]:
    try:
        Query(messages=[message], model=model)
    except ValueError:
        continue
    raise AssertionError("不合约定的请求进入代理")
print("正常终态和提前断流均已识别")
