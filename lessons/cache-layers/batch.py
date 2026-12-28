import asyncio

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

a = ("A", "contract@1", "small")
b = ("B", "contract@1", "small")
c = ("A", "contract@2", "small")
result, calls, peak = asyncio.run(batch([a, b, a, c]))
assert result[0] == result[2] and len(set(result)) == 3
assert calls == 3 and peak == 2
assert asyncio.run(batch([])) == ([], 0, 0)
print("输入 4 项，计算 3 次，峰值 2")
