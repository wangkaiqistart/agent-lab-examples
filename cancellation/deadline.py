"""调用方只决定何时不再等。后台任务必须有明确的负责者。"""

import asyncio
from math import isfinite


class Runtime:
    def __init__(self):
        self.pending = set()
        self.count = 0

    async def attempt(self, handler, seconds):
        """到期后发出取消信号，调用方先获得超时结果。
        仍在运行的任务被登记，稍后可观察其终态。"""
        task = asyncio.create_task(handler())
        self.count += 1
        try:
            done, _ = await asyncio.wait({task}, timeout=seconds)
            if done:
                return "OK", task.result()
            return "TOOL_TIMEOUT", None
        finally:
            # wait 不会替调用者回收任务。保留强引用，连迟到的异常也要读取。
            if not task.done():
                task.cancel()
                self.pending.add(task)

    async def invoke(self, handler, *, risk, idempotent, retries=3, seconds=0.01):
        """即使配置误标幂等，写入超时仍要先核对业务回执。
        只读且幂等才消耗额外次数。"""
        if type(retries) is not int or retries < 0:
            raise ValueError("无效预算")
        if type(seconds) not in (int, float) or not isfinite(seconds) or seconds <= 0:
            raise ValueError("无效预算")
        if risk not in ("read", "write"):
            raise ValueError("未知风险")
        budget = 1 + (retries if risk == "read" and idempotent is True else 0)
        for _ in range(budget):
            result = await self.attempt(handler, seconds)
            if result[0] != "TOOL_TIMEOUT":
                break
        return result

    async def drain(self):
        # 本例后台一定会由测试释放。生产环境需要另外制定最长收尾时间。
        tasks = list(self.pending)
        results = await asyncio.gather(*tasks, return_exceptions=True)
        self.pending.difference_update(tasks)
        return results


async def demo():
    async def busy():
        await asyncio.Event().wait()

    for risk in ("write", "read"):
        rt = Runtime()
        status, _ = await rt.invoke(busy, risk=risk, idempotent=True)
        await rt.drain()
        print(risk, status, "实际尝试", rt.count)


if __name__ == "__main__":
    asyncio.run(demo())
