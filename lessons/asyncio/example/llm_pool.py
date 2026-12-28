import asyncio
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx

def wait_seconds(value):
    if value is None:
        return 1
    if value.isdecimal():
        return int(value)
    when = parsedate_to_datetime(value)
    return max(0, (when - datetime.now(timezone.utc)).total_seconds())

class LLMPool:
    def __init__(self, client: httpx.AsyncClient, max_concurrent: int = 5):
        if max_concurrent <= 0:
            raise ValueError("并发数必须大于零")
        self.client = client
        self.gate = asyncio.Semaphore(max_concurrent)

    async def call(self, prompt: str) -> str:
        for attempt in range(3):
            async with self.gate:
                response = await self.client.post("/chat", json={"prompt": prompt})
            if response.status_code == 429 and attempt < 2:
                # 等待期间释放并发名额。
                await asyncio.sleep(wait_seconds(response.headers.get("Retry-After")))
                continue
            response.raise_for_status()
            return response.json()["reply"]

    async def call_batch(self, prompts: list[str]) -> list[str]:
        return await asyncio.gather(*(self.call(p) for p in prompts))

async def main():
    seen = []
    def respond(request):
        seen.append(request)
        if len(seen) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json={"reply": "ok"})

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(respond), base_url="https://example.invalid", timeout=5
    ) as client:
        result = await LLMPool(client, 2).call_batch(["A", "B"])
        assert result == ["ok", "ok"] and len(seen) == 3
        print(result)

if __name__ == "__main__":
    asyncio.run(main())
