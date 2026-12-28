from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from model_call import ModelRequest, call_with_policy
from protocols import FakeDeepSeek, FakeOpenAIResponses, chat, responses

Queue = Literal["account", "payment", "technical"]
Priority = Literal["low", "normal", "high"]
Reason = Annotated[str, StringConstraints(min_length=5, max_length=120)]


class TicketRoute(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", strict=True)
    queue: Queue
    priority: Priority
    reason: Reason


def parse_route(raw: str) -> TicketRoute:
    """离线检查一条已有回复，不再发请求。"""
    return TicketRoute.model_validate_json(raw)

def route_ticket(provider, ticket, *, incident_confirmed=False, **policy):
    request = ModelRequest(
        rules="只返回 JSON。queue 选 account、payment 或 technical，"
        "priority 选 low、normal 或 high，reason 写 5 到 120 字。不要添加其他字段。",
        task=ticket,
    )
    run = call_with_policy(provider, request, TicketRoute, **policy)
    if run.value and run.value.priority == "high" and incident_confirmed is not True:
        # 故障状态由宿主提供，模型不能自行确认或审批。
        run.error = "needs_review"
        run.value = None
    return run

if __name__ == "__main__":
    ticket = "客户重置密码后仍无法登录"
    blank = {"queue": "account", "priority": "high", "reason": " " * 5}
    weak = dict(blank, reason="感觉这个比较急")
    normal = dict(blank, priority="normal", reason="密码重置后仍无法登录")
    for adapter, reply in [(FakeDeepSeek, chat), (FakeOpenAIResponses, responses)]:
        provider = adapter(TimeoutError(), reply(blank), reply(weak, request_id="retry-2"))
        run = route_ticket(provider, ticket, wait=lambda _: None)
        assert len(run.history) == 3 and run.value is None and run.error == "needs_review"
        assert run.history[1].error_code == "reason: string_too_short"
        result = route_ticket(adapter(reply(normal)), ticket)
        assert result.value.queue == "account"
        print(adapter.__name__, "超时 → 理由为空 → 待核实，普通工单建议转账号组")
