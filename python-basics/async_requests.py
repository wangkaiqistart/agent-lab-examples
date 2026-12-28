"""通过本地传输层并发读取，测试不依赖真实网络和机器快慢。"""

import asyncio

import httpx


class ReadFailed(Exception):
    """只包装已耗尽重试机会的暂时性失败。"""


async def fetch(client, name, pause=asyncio.sleep):
    """请求本身带超时。只在幂等读取超时时退避，状态码交由上层判断。"""
    for attempt in range(3):
        try:
            response = await client.get("/" + name, timeout=2)
            response.raise_for_status()
            return response.json()["result"]
        except httpx.TimeoutException as error:
            if attempt == 2:
                raise ReadFailed(name) from error
            await pause(0.1 * 2**attempt)


async def read_all(transport, names, limit=2, timeout=5):
    """信号量约束同时在途的任务，外层截止时间覆盖排队与退避。"""
    if type(limit) is not int or limit < 1:
        raise ValueError("并发数必须为正整数")
    gate = asyncio.Semaphore(limit)
    async with httpx.AsyncClient(transport=transport, base_url="https://lab.invalid") as client:

        async def one(name):
            async with gate:
                return await fetch(client, name)

        async with asyncio.timeout(timeout):
            async with asyncio.TaskGroup() as group:
                jobs = [group.create_task(one(name)) for name in names]
    return [job.result() for job in jobs]


if __name__ == "__main__":

    async def respond(request):
        return httpx.Response(200, json={"result": request.url.path})

    print(asyncio.run(read_all(httpx.MockTransport(respond), ["orders", "policy", "stock"])))
