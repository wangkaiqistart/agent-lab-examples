"""注册、选版、运行分开，以便测试两个时间点之间的配置变化。"""

import asyncio
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class Tool:
    version: str
    handler: object


class Registry:
    def __init__(self):
        self.definitions = {}
        self.route = {}

    def register(self, name, tool):
        slot = (name, tool.version)
        if slot in self.definitions:
            raise ValueError("版本已注册")
        self.definitions[slot] = tool
        self.route[name] = tool.version

    def snapshot(self):
        # 只冻结映射不够，定义本身也必须避免携带共享的可变配置。
        return MappingProxyType({k: self.definitions[k, v] for k, v in self.route.items()})


class ToolRuntime:
    def __init__(self):
        self.disabled = set()
        self.available = True

    async def invoke(self, snapshot, call_id, name, args, allowed=True, timeout=1):
        """版本来自旧快照，开关和权限来自执行时刻。
        拒绝也携带原调用编号。"""

        def reply(code, value=None):
            return (call_id, code, value)

        tool = snapshot.get(name)
        if not tool or name in self.disabled:
            return reply("TOOL_DISABLED")
        if (
            not isinstance(args, dict)
            or set(args) != {"city"}
            or not isinstance(args["city"], str)
            or not args["city"].strip()
        ):
            return reply("INVALID_ARGUMENT")
        if allowed is not True:
            return reply("PERMISSION_DENIED")
        if not self.available:
            return reply("DEPENDENCY_UNAVAILABLE")
        try:
            async with asyncio.timeout(timeout):
                data = await tool.handler(args["city"])
        except TimeoutError:
            return reply("TIMEOUT")
        except Exception:
            # 不把处理器堆栈回传给模型。任务取消仍交给外层处理。
            return reply("HANDLER_ERROR")
        if not isinstance(data, dict) or set(data) != {"temp"} or type(data["temp"]) is not int:
            return reply("INVALID_OUTPUT")
        return reply("OK", {"version": tool.version, **data})


async def demo():
    async def weather(city):
        return {"temp": 27}

    r = Registry()
    rt = ToolRuntime()
    r.register("weather", Tool("1.0.0", weather))
    old = r.snapshot()
    r.register("weather", Tool("2.0.0", weather))
    for view in (old, r.snapshot()):
        print(await rt.invoke(view, "c7", "weather", {"city": "北京"}))
    rt.disabled.add("weather")
    print(await rt.invoke(old, "c7", "weather", {"city": "北京"}))


if __name__ == "__main__":
    asyncio.run(demo())
