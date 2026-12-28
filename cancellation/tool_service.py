"""把模型提议、运行策略、人工确认和工具执行接起来。仅使用本地替身。"""

import asyncio
from dataclasses import dataclass, replace

from deadline import Runtime


@dataclass(frozen=True)
class Context:
    tenant: str
    user: str
    scopes: frozenset[str]
    mode: str = "plan"


@dataclass(frozen=True)
class Call:
    trace: str
    id: str
    name: str
    order: str

    def key(self, ctx):
        return (ctx.tenant, ctx.user, self.trace, self.id, self.name, self.order)


# 内部唯一名、权限、风险。外侧名称与执行入口共用一份映射。
TOOLS = {
    "order_get_status": ("order.get_status", "order:read", "read"),
    "order_cancel": ("order.cancel", "order:cancel", "write"),
    "mcp_status": ("mcp.shop.status", "order:read", "read"),
}


class Service:
    def __init__(self):
        self.runtime = Runtime()
        self.orders = {("T1", "A7"): ("u1", "pending"), ("T1", "B2"): ("u2", "paid")}
        self.tickets = {}
        self.audit = []
        self.writes = 0
        self.lock = asyncio.Lock()

    def project(self, ctx):
        return {
            alias: kind
            for alias, (kind, scope, risk) in TOOLS.items()
            if scope in ctx.scopes and (risk == "read" or ctx.mode == "execute")
        }

    def decide(self, key, approved):
        if self.tickets.get(key) != "waiting":
            raise ValueError("只有待审票据可处理")
        self.tickets[key] = "approved" if approved is True else "rejected"

    async def invoke(self, ctx, snapshot, call, reader=None):
        def result(code, body=None):
            self.audit.append((call.trace, call.id, ctx.tenant, ctx.user, call.name, code))
            return {"role": "tool", "tool_call_id": call.id, "code": code, "content": body}

        if call.name not in TOOLS:
            return result("TOOL_NOT_FOUND")
        name, scope, risk = TOOLS[call.name]
        if (
            not isinstance(call.order, str)
            or not call.order.strip()
            or call.order.strip() != call.order
        ):
            return result("INVALID_ARGUMENT")
        if snapshot.get(call.name) != name:
            return result("NOT_VISIBLE")
        if scope not in ctx.scopes:
            return result("PERMISSION_DENIED")
        if risk == "write" and ctx.mode != "execute":
            return result("READ_ONLY")
        record = (ctx.tenant, call.order)
        if record not in self.orders or self.orders[record][0] != ctx.user:
            return result("OUT_OF_SCOPE")
        if risk == "write":
            # 单进程教学实现，在同一把锁内核对、领取和修改本地记录。
            async with self.lock:
                key = call.key(ctx)
                phase = self.tickets.setdefault(key, "waiting")
                if phase != "approved":
                    return result(
                        {
                            "waiting": "APPROVAL_REQUIRED",
                            "rejected": "REJECTED",
                            "used": "ALREADY_APPLIED",
                        }[phase]
                    )
                if self.orders[record][1] != "pending":
                    return result("STATE_CHANGED")
                self.tickets[key] = "used"
                self.orders[record] = (ctx.user, "cancelled")
                self.writes += 1
                return result("OK", "cancelled")

        async def lookup():
            if reader is not None:
                return await reader(record)
            return self.orders[record][1]

        code, status = await self.runtime.invoke(
            lookup, risk="read", idempotent=True, retries=1
        )
        if code != "OK":
            return result(code)
        if not isinstance(status, str) or status not in ("pending", "paid", "cancelled"):
            return result("INVALID_OUTPUT")
        return result("OK", status)


def setup():
    service = Service()
    ctx = Context("T1", "u1", frozenset({"order:read", "order:cancel"}), "execute")
    return service, ctx, service.project(ctx), Call("run1", "c1", "order_cancel", "A7")


async def demo():
    app, ctx, snapshot, call = setup()
    print((await app.invoke(ctx, snapshot, call))["code"], "写入", app.writes)
    app.decide(call.key(ctx), True)
    for who in [replace(ctx, mode="plan"), ctx, ctx]:
        print((await app.invoke(who, snapshot, call))["code"], "写入", app.writes)
    print(
        (await app.invoke(ctx, snapshot, replace(call, id="c2", name="mcp_status")))["content"]
    )


if __name__ == "__main__":
    asyncio.run(demo())
