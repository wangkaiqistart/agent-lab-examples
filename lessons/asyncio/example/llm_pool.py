import asyncio
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import httpx

def wait_seconds(value, now=None):
    if value is None:
        return 1
    value = value.strip()
    if value.isascii() and value.isdigit():
        digits = value.lstrip("0") or "0"
        if len(digits) > 9:
            raise ValueError("等待秒数超出示例范围")
        return int(digits)
    when = parsedate_to_datetime(value)
    if when.tzinfo is None:
        raise ValueError("等待日期缺少时区")
    return max(0, (when - (now or datetime.now(timezone.utc))).total_seconds())

class LLMPool:
    def __init__(self, client, max_concurrent=5, *, sleep=asyncio.sleep):
        if type(max_concurrent) is not int or max_concurrent <= 0:
            raise ValueError("并发数必须为正整数")
        self.client = client
        self.gate = asyncio.Semaphore(max_concurrent)
        self.sleep = sleep

    async def call(self, prompt):
        for attempt in range(3):
            async with self.gate:
                response = await self.client.post("/chat", json={"prompt": prompt})
            if response.status_code != 429 or attempt == 2:
                body = response.raise_for_status().json()
                reply = body.get("reply") if isinstance(body, dict) else None
                if not isinstance(reply, str) or not reply.strip():
                    raise ValueError("响应缺少有效正文")
                return reply.strip()
            try:
                delay = wait_seconds(response.headers.get("Retry-After"))
            except (ValueError, TypeError, OverflowError):
                response.raise_for_status()
            # 退避不占并发名额，最晚何时停止等待由调用方决定。
            await self.sleep(delay)

    async def call_batch(self, prompts):
        # 小批量输入先读完，避免迭代中断后仍有请求发出去。
        batch = list(prompts)
        tasks = []
        try:
            for prompt in batch:
                tasks.append(asyncio.create_task(self.call(prompt)))
            return await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

async def main():
    sent, delays = [], []
    done = asyncio.Event()

    async def pause(seconds):
        delays.append(seconds)
        await done.wait()

    def reply(request):
        name = json.loads(request.content)["prompt"]
        sent.append(name)
        if sent == ["A"]:
            return httpx.Response(429, headers={"Retry-After": "3"})
        if name == "B":
            done.set()
        return httpx.Response(200, json={"reply": name + "完成"})

    async with httpx.AsyncClient(
        base_url="https://chat.invalid", transport=httpx.MockTransport(reply)
    ) as client:
        pool = LLMPool(client, 1, sleep=pause)
        async with asyncio.timeout(1):
            answers = await pool.call_batch(["A", "B"])
        assert sent == ["A", "B", "A"] and delays == [3]
        assert answers == ["A完成", "B完成"] and not client.is_closed
    assert client.is_closed
    print(sent, answers)

if __name__ == "__main__":
    asyncio.run(main())
