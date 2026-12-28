import asyncio
from time import monotonic_ns

def overlap(a, b):
    return max(a["start"], b["start"]) < min(a["end"], b["end"])

async def main():
    gate = asyncio.Barrier(2)
    async def review(name, scope):
        start = monotonic_ns()
        await gate.wait()
        await asyncio.sleep(0)
        return dict(name=name, scope=scope, start=start, end=monotonic_ns())

    a, b = await asyncio.gather(
        review("source", ("app/orders.py",)),
        review("coverage", ("tests/test_orders.py",)),
    )
    assert (a["name"], b["name"]) == ("source", "coverage")
    parallel = overlap(a, b)
    assert a["scope"] != b["scope"] and parallel
    touching = overlap({"start": 0, "end": 3}, {"start": 3, "end": 7})
    assert not touching

asyncio.run(main())
print("两个审查区间重叠，串行对照不重叠")
