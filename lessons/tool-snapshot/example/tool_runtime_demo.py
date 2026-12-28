"""运行 python tool_runtime_demo.py，观察一轮快照中的六个调用。"""
import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=80)
    description: str = Field(min_length=1, max_length=500)
    priority: Literal["low", "medium", "high"] = "medium"


class Receipt(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    status: Literal["created"]
    ticket_id: str = Field(pattern=r"^T-[0-9]+$")


@dataclass(frozen=True)
class Definition:
    version: str
    write: Callable[[Ticket], Awaitable[dict]]
    name: str = "create_ticket"
    permission: str = "ticket:write"
    timeout: float = 1.0

    def schema(self):
        return {"name": self.name, "description": "创建一张故障工单",
                "parameters": Ticket.model_json_schema()}


class Registry:
    def __init__(self):
        self.versions = {}
        self.active = {}

    def register(self, definition):
        key = (definition.name, definition.version)
        if key in self.versions:
            raise ValueError("重复版本")
        self.versions[key] = definition
        self.active[definition.name] = definition

    def snapshot(self):
        # 复制后再只读封装，后续注册不会改变进行中的请求。
        return MappingProxyType(self.active.copy())


@dataclass(frozen=True)
class Access:
    user: str
    permissions: frozenset[str]
    approved: frozenset[str]


class Runtime:
    def __init__(self):
        self.audit = []
        self.disabled = set()
        self.online = True

    async def invoke(self, view, cid, name, args, access):
        selected = view.get(name)

        def finish(code, data=None):
            # 日志不收录工单正文、原始入参和内部异常。
            version = selected.version if selected else None
            self.audit.append((cid, name, version, access.user, code))
            return {"tool_call_id": cid, "code": code, "data": data}

        if selected is None:
            return finish("UNKNOWN_TOOL")
        if name in self.disabled:
            return finish("TOOL_DISABLED")
        try:
            ticket = Ticket.model_validate(args)
        except ValidationError:
            return finish("INVALID_ARGUMENT")

        if selected.permission not in access.permissions:
            return finish("PERMISSION_DENIED")
        if cid not in access.approved:
            return finish("APPROVAL_REQUIRED")
        if not self.online:
            return finish("DEPENDENCY_UNAVAILABLE")

        # 写操作不自动重发。调用方取消时让 CancelledError 继续向外传播。
        try:
            async with asyncio.timeout(selected.timeout):
                raw = await selected.write(ticket)
        except TimeoutError:
            return finish("TIMEOUT")
        except Exception:
            return finish("INTERNAL_ERROR")
        try:
            receipt = Receipt.model_validate(raw)
        except ValidationError:
            return finish("INVALID_OUTPUT")
        return finish("OK", receipt.model_dump())


async def main():
    entered = []

    async def create(ticket):
        entered.append(ticket.title)
        if ticket.title == "服务异常":
            raise RuntimeError("内部错误详情")
        return {"ticket_id": "T-1001", "status": "created"}

    registry = Registry()
    registry.register(Definition("v1", create))
    view = registry.snapshot()
    print("模型可见工具:", view["create_ticket"].schema()["name"])
    runtime = Runtime()
    writer = Access("user-7", frozenset({"ticket:write"}), frozenset({"call-4", "call-5"}))
    guest = Access("user-8", frozenset(), frozenset())
    cases = [
        ("   ", writer, "INVALID_ARGUMENT"),
        ("退款失败", guest, "PERMISSION_DENIED"),
        ("退款失败", writer, "APPROVAL_REQUIRED"),
        ("  退款失败 ", writer, "OK"),
        ("服务异常", writer, "INTERNAL_ERROR"),
        ("退款失败", writer, "TOOL_DISABLED"),
    ]
    for i, (title, person, expected) in enumerate(cases, start=1):
        if i == 6:
            runtime.disabled.add("create_ticket")
        cid = f"call-{i}"
        args = {"title": title, "description": "用户已等待两天"}
        result = await runtime.invoke(view, cid, "create_ticket", args, person)
        assert result["tool_call_id"] == cid and result["code"] == expected
        assert runtime.audit[-1] == (cid, "create_ticket", "v1", person.user, expected)
        if expected == "OK":
            assert result["data"] == {"ticket_id": "T-1001", "status": "created"}
        else:
            assert result["data"] is None
        detail = " " + json.dumps(result["data"], sort_keys=True) if result["data"] else ""
        print(f"{cid} -> {expected}{detail}")

    assert entered == ["退款失败", "服务异常"] and len(runtime.audit) == 6
    print("验收通过: 4 条拒绝路径未进入 handler，内部异常也没有泄漏 Python 堆栈")
    print("验收通过: 成功结果保留 tool_call_id，旧快照中的停用工具仍被拒绝")
    print("审计记录数:", len(runtime.audit))


if __name__ == "__main__":
    asyncio.run(main())
