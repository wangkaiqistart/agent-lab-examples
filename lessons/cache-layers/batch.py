import asyncio
from unittest import TestCase

test = TestCase()

async def batch(keys):
    gate = asyncio.Semaphore(2)
    active = peak = calls = 0

    async def work(key):
        nonlocal active, peak, calls
        async with gate:
            calls += 1
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(0)
                return "/".join(key)
            finally:
                active -= 1

    unique = list(dict.fromkeys(keys))
    values = await asyncio.gather(*(work(k) for k in unique))
    by_key = dict(zip(unique, values, strict=True))
    return [by_key[k] for k in keys], calls, peak

a = ("A", "contract@1", "small@1")
b = ("B", "contract@1", "small@1")
c = ("A", "contract@2", "small@1")
keys = [a, b, a, c]
result, calls, peak = asyncio.run(batch(keys))
test.assertEqual(result, ["/".join(k) for k in keys])
test.assertEqual(calls, 3)
test.assertEqual(peak, 2)
d = ("A", "contract@1", "small@2")
test.assertEqual(asyncio.run(batch([a, d])), (["A/contract@1/small@1", "A/contract@1/small@2"], 2, 2))
test.assertEqual(asyncio.run(batch([])), ([], 0, 0))
print(f"输入 {len(keys)} 项，计算 {calls} 次，峰值 {peak}")
