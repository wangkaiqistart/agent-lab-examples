import asyncio
from datetime import datetime, timezone
import json
import httpx
from llm_pool import LLMPool, wait_seconds

async def check():
    now = datetime(2026, 1, 2, 8, tzinfo=timezone.utc)
    assert wait_seconds("Fri, 02 Jan 2026 08:00:05 GMT", now) == 5
    assert wait_seconds("Fri, 02 Jan 2026 07:59:59 GMT", now) == 0
    entered, release = asyncio.Event(), asyncio.Event()
    requests, waits, cleaned = [], [], []
    active = peak = 0

    async def pause(n):
        waits.append(n)

    async def reply(request):
        nonlocal active, peak
        name = json.loads(request.content)["prompt"]
        requests.append(name)
        active += 1
        peak = max(active, peak)
        try:
            if name == "hold":
                entered.set()
                await release.wait()
            if name == "too_long":
                return httpx.Response(429, headers={"Retry-After": "9" * 360})
            if name in {"429", "401", "503"}:
                return httpx.Response(int(name))
            await asyncio.sleep(0)
            return httpx.Response(200, json={"reply": name})
        finally:
            active -= 1
            cleaned.append(name)

    async with httpx.AsyncClient(
        base_url="https://chat.invalid", transport=httpx.MockTransport(reply)
    ) as client:
        for bad in (True, 0, -1, 1.5):
            try:
                LLMPool(client, bad)
            except ValueError:
                continue
            raise AssertionError("接受了非法并发数")
        pool = LLMPool(client, 2, sleep=pause)
        def broken_input():
            yield "不能发出"
            raise ValueError("批次输入中断")

        try:
            await pool.call_batch(broken_input())
        except ValueError as exc:
            assert str(exc) == "批次输入中断"
        else:
            raise AssertionError("输入异常丢失")
        await asyncio.sleep(0)
        assert requests == []
        assert await pool.call_batch([]) == [] and requests == []
        assert await pool.call_batch(["x", "y", "z"]) == ["x", "y", "z"]
        assert peak == 2 and active == 0
        for name, count in [("429", 3), ("401", 1), ("503", 1)]:
            waits.clear()
            try:
                await pool.call(name)
            except httpx.HTTPStatusError as exc:
                assert exc.response.status_code == int(name)
            else:
                raise AssertionError("状态错误没有传给调用方")
            assert requests.count(name) == count and waits == [1] * (count - 1)
        waits.clear()
        try:
            await pool.call("too_long")
        except httpx.HTTPStatusError as exc:
            assert exc.response.status_code == 429 and not waits
        else:
            raise AssertionError("等待时间超出范围时要保留 429")
        single = LLMPool(client, 1)
        task = asyncio.create_task(single.call("hold"))
        await entered.wait()
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            assert cleaned[-1] == "hold" and active == 0
        else:
            raise AssertionError("取消信号丢失")
        assert await single.call("again") == "again"
        try:
            await pool.call_batch(["hold", "401"])
        except httpx.HTTPStatusError as exc:
            assert exc.response.status_code == 401 and active == 0
            assert cleaned.count("hold") == 2
        else:
            raise AssertionError("批次故障没有传给调用方")
        try:
            await pool.call("  ")
        except ValueError as exc:
            assert "正文" in str(exc)
        else:
            raise AssertionError("空回答进入了结果")
        assert not client.is_closed
    assert client.is_closed
    print("峰值 2，限流重试两次，取消后名额可复用")

if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(check(), timeout=3))
