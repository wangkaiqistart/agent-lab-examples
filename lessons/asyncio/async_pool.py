import asyncio
from unittest import TestCase

test = TestCase()

class LLMPool:
    def __init__(self, limit):
        if type(limit) is not int or limit <= 0:
            raise ValueError("至少需要一个并发许可")
        self.slots = asyncio.Semaphore(limit)
        self.running = self.peak = 0

    async def call(self, prompt):
        async with self.slots:
            self.running += 1
            self.peak = max(self.peak, self.running)
            try:
                await asyncio.sleep(0)
                if prompt == "slow":
                    raise TimeoutError(prompt)
                return prompt.upper()
            finally:
                self.running -= 1

async def main():
    for invalid in [0, -1, True, 1.5]:
        try:
            LLMPool(invalid)
        except ValueError:
            continue
        raise AssertionError("非法上限会导致无限等待或错误计数")
    test.assertEqual(await LLMPool(1).call("one"), "ONE")
    pool = LLMPool(2)
    messages = ["a", "slow", "b", "c"]
    results = await asyncio.gather(*(pool.call(x) for x in messages),
                                   return_exceptions=True)
    test.assertTrue(isinstance(results[1], TimeoutError))
    test.assertEqual(results[1].args, ("slow",))
    test.assertEqual([r for r in results if isinstance(r, str)], ["A", "B", "C"])
    test.assertEqual(pool.running, 0)
    test.assertEqual(pool.peak, 2)
    test.assertEqual(await pool.call("d"), "D")
    test.assertEqual(pool.running, 0)
    successes = sum(isinstance(value, str) for value in results)
    print(f"并发峰值 {pool.peak}｜成功 {successes} 次｜失败 {len(results) - successes} 次")

asyncio.run(main())
