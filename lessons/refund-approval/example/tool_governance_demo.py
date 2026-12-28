"""只用合成数据，串行演示退款审批和结果核对。"""
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
import json

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Order(Input):
    order_id: str = Field(pattern=r"^ord_[0-9]{4}$")


class Refund(Order):
    cents: int = Field(gt=0, le=100_000)
    reason: str = Field(min_length=2, max_length=80)


class Inspect(Input):
    action: str


@dataclass(frozen=True)
class ToolPolicy:
    schema: type[Input]
    permission: str
    effect: str
    description: str
    attempts: int = 1


TOOLS = {
    "get_order": ToolPolicy(Order, "order:read", "read", "按订单号查询订单状态", 2),
    "create_refund": ToolPolicy(Refund, "refund:create", "write", "按批准的金额和理由申请退款"),
    "run_shell": ToolPolicy(Inspect, "shell:run", "simulation", "模拟检查当前环境"),
}


@dataclass(frozen=True)
class ExecutionContext:
    # 可信会话，在模型参数之外传入。默认值只用于下方合成用例。
    trace: str = "run-a"
    tenant: str = "east"
    user: str = "u1"
    request_key: str = "R1"
    mode: str = "default"
    ticket: str | None = None
    now: int = 10
    permissions: frozenset = frozenset({"order:read", "refund:create", "shell:run"})
    allowed_tools: frozenset = frozenset(TOOLS)
    deny: frozenset = frozenset({"run_shell"})


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    args: dict


def fingerprint(ctx, name, args):
    fields = [ctx.tenant, ctx.user, ctx.request_key, name, args.model_dump()]
    data = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def redact(value):
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, dict):
        private = ("email", "token", "password", "secret", "authorization")
        return {k: "***" if any(p in k.lower() for p in private) else redact(v)
                for k, v in value.items()}
    return value


def model_tools(ctx):
    return [{"name": name, "description": spec.description,
             "parameters": spec.schema.model_json_schema()}
            for name, spec in TOOLS.items()
            if name in ctx.allowed_tools and name not in ctx.deny
            and spec.permission in ctx.permissions and (ctx.mode != "plan" or spec.effect == "read")]


class ToolRuntime:
    def __init__(self):
        self.audit = []
        self.calls = Counter()
        self.orders = {("east", "u1", "ord_1001"): {"status": "paid", "balance": 39900}}
        self.approvals, self.receipts = {}, {}
        self.expire_read_once = False
        self.lose_reply = False

    def approve(self, ticket, ctx, raw, until):
        # 仅模拟可信审批界面，不能注册为模型工具。
        if ticket in self.approvals:
            raise ValueError("票据已登记")
        intent = fingerprint(ctx, "create_refund", Refund.model_validate(raw))
        self.approvals[ticket] = (intent, until, False)

    def prepare(self, call, ctx):
        name = call.name
        spec = TOOLS.get(name)
        if spec is None:
            return "deny", "UNKNOWN_TOOL", None
        try:
            args = spec.schema.model_validate(call.args)
        except ValidationError:
            return "deny", "INVALID_ARGUMENT", None

        if name in ctx.deny:
            return "deny", "DENY_RULE", None
        if ctx.mode == "plan" and spec.effect != "read":
            return "deny", "PLAN_MODE_DENIED", None
        if name not in ctx.allowed_tools:
            return "deny", "TOOL_NOT_ALLOWED", None
        if spec.permission not in ctx.permissions:
            return "deny", "PERMISSION_DENIED", None

        if name == "run_shell":
            if args.action != "inspect":
                return "deny", "UNSUPPORTED_ACTION", None
            return "allow", "SIMULATE", args

        if name == "create_refund" and not ctx.request_key.strip():
            return "deny", "MISSING_KEY", None
        self.calls["lookup"] += 1
        row = self.orders.get((ctx.tenant, ctx.user, args.order_id))
        if row is None:
            return "deny", "OUT_OF_SCOPE", None
        if name == "get_order":
            return "allow", "READ", row

        key = (ctx.tenant, ctx.user, ctx.request_key)
        digest = fingerprint(ctx, name, args)
        # 先核对历史受理，已扣过的金额不能再当成一笔新申请检查。
        if key in self.receipts:
            saved, receipt = self.receipts[key]
            if saved != digest:
                return "deny", "KEY_CONFLICT", None
            return "allow", "ALREADY_ACCEPTED", receipt
        if row["status"] != "paid" or row["balance"] < args.cents:
            return "deny", "BUSINESS_RULE_DENIED", None
        approved, expires, used = self.approvals.get(ctx.ticket, (None, 0, True))
        if approved != digest or ctx.now >= expires or used:
            action = "deny" if ctx.mode == "dontAsk" else "confirm"
            return action, "APPROVAL_REQUIRED", None
        return "allow", "APPROVED", (row, key, digest, expires, args.cents)

    def execute(self, name, ctx, data):
        self.calls[name] += 1
        if name == "run_shell":
            return {"simulation": True}
        if name == "get_order":
            if self.expire_read_once:
                self.expire_read_once = False
                raise TimeoutError
            return {**data, "customer": {"email": "sample@example.invalid", "access_token": "demo"}}

        row, key, digest, expires, cents = data
        self.approvals[ctx.ticket] = (digest, expires, True)
        row["balance"] -= cents
        receipt = {"status": "accepted", "request_key": key[-1], "cents": cents}
        self.receipts[key] = (digest, receipt)
        if self.lose_reply:
            raise TimeoutError
        return receipt

    def invoke(self, call, ctx):
        def audit(stage, result):
            self.audit.append((ctx.trace, call.id, ctx.tenant, ctx.user, call.name, stage, result))

        def finish(code, payload=None):
            return dict(tool_call_id=call.id, tool_name=call.name, action=action,
                        ok=code in ("OK", "ALREADY_ACCEPTED"), code=code, data=redact(payload))

        action, code, data = self.prepare(call, ctx)
        audit("decision", (action, code))
        if action != "allow" or code == "ALREADY_ACCEPTED":
            return finish(code, data)
        spec = TOOLS[call.name]
        for attempt in range(1, spec.attempts + 1):
            try:
                result = self.execute(call.name, ctx, data)
            except TimeoutError:
                audit("execution", (attempt, "TIMEOUT"))
                if spec.effect != "read":
                    return finish("TIMEOUT_UNKNOWN")
                if attempt == spec.attempts:
                    return finish("TIMEOUT")
            else:
                audit("execution", (attempt, "OK"))
                return finish("OK", result)


ORDER = {"order_id": "ord_1001"}
REQUEST = {**ORDER, "cents": 10000, "reason": "重复购买"}


def demo():
    rt, ctx = ToolRuntime(), ExecutionContext()
    refund = ToolCall("c2", "create_refund", REQUEST)
    print(rt.invoke(ToolCall("c1", "get_order", ORDER), ctx))
    print(rt.invoke(refund, ctx))
    rt.approve("P1", ctx, REQUEST, until=20)
    print(rt.invoke(replace(refund, id="c3"), replace(ctx, ticket="P1")))
    fake = {**REQUEST, "user_id": "u2", "approved": True}
    print(rt.invoke(replace(refund, id="c4", args=fake), ctx))
    shell = ToolCall("c5", "run_shell", {"action": "inspect"})
    print(rt.invoke(shell, replace(ctx, mode="bypassPermissions")))
    print(rt.invoke(replace(refund, id="c6"), replace(ctx, mode="plan")))
    print("退款受理", len(rt.receipts), "模拟 Shell", rt.calls["run_shell"], "审计", len(rt.audit))


if __name__ == "__main__":
    demo()
