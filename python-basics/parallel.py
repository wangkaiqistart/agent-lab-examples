"""用事件控制协程相遇，无需拿机器上的毫秒差猜测是否并发。"""

import asyncio


async def demo():
    """两个协程都进入读取才会释放事件。
    如果把创建任务改成依次等待，将触发外层超时。"""
    ready = asyncio.Event()
    started = []

    async def read(name):
        started.append(name)
        if len(started) == 2:
            ready.set()
        await ready.wait()
        return name + "完成"

    async with asyncio.timeout(1):
        async with asyncio.TaskGroup() as group:
            order = group.create_task(read("订单"))
            policy = group.create_task(read("政策"))
    return order.result(), policy.result()


assert asyncio.run(demo()) == ("订单完成", "政策完成")
