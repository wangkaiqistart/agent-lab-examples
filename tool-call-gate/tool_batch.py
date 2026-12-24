"""并发完成的任务携带各自的原始调用 ID，不使用完成顺序分配结果。"""

import asyncio


async def execute_bound(runtime, call, ctx):
    """并行任务完成顺序可以改变。
    用原始 ID 收集，不靠列表下标猜配对关系。"""
    result = await runtime.execute(call, ctx)
    if result["tool_call_id"] != call.id:
        raise ValueError("调用关联错误")
    return call.id, result


async def batch(runtime, calls, ctx):
    if len({c.id for c in calls}) != len(calls):
        raise ValueError("重复调用 ID")
    if not runtime.tool.idempotent:
        raise ValueError("示例只并发读取")
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(execute_bound(runtime, c, ctx)) for c in calls]
        pairs = [await task for task in asyncio.as_completed(tasks)]
    return dict(pairs)
