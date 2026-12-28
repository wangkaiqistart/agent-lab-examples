from dataclasses import replace
import pytest
from tool_governance_demo import ExecutionContext, ORDER, REQUEST, ToolCall, ToolRuntime, model_tools


@pytest.fixture
def setup():
    rt, ctx = ToolRuntime(), ExecutionContext()
    rt.approve("P1", ctx, REQUEST, 20)
    return rt, replace(ctx, ticket="P1"), ToolCall("c1", "create_refund", REQUEST)


def blocked(rt, result, code):
    assert result["code"] == code and not result["ok"]
    assert not rt.receipts and rt.calls["create_refund"] == 0
    assert rt.audit[-1][1] == result["tool_call_id"]


def test_hard_deny(setup):
    rt, ctx, _ = setup
    call = ToolCall("s", "run_shell", {"action": "inspect"})
    blocked(rt, rt.invoke(call, replace(ctx, mode="bypassPermissions")), "DENY_RULE")
    assert not rt.calls


def test_plan_first(setup):
    rt, ctx, call = setup
    ctx = replace(ctx, mode="plan", permissions=frozenset())
    blocked(rt, rt.invoke(call, ctx), "PLAN_MODE_DENIED")
    assert not rt.calls


def test_arguments(setup):
    rt, ctx, call = setup
    for patch in [{"approved": True}, {"user_id": "u2"}, {"cents": True}, {"reason": "  "}]:
        blocked(rt, rt.invoke(replace(call, args=REQUEST | patch), ctx), "INVALID_ARGUMENT")
    assert not rt.calls


def test_role(setup):
    rt, ctx, call = setup
    blocked(rt, rt.invoke(call, replace(ctx, permissions=frozenset())), "PERMISSION_DENIED")
    assert rt.calls["lookup"] == 0


def test_approval_binding(setup):
    rt, ctx, call = setup
    for change in [{"cents": 39900}, {"reason": "改主意"}]:
        result = rt.invoke(replace(call, args=REQUEST | change), replace(ctx, mode="bypassPermissions"))
        blocked(rt, result, "APPROVAL_REQUIRED")
        assert result["action"] == "confirm"
    blocked(rt, rt.invoke(call, replace(ctx, now=20)), "APPROVAL_REQUIRED")
    assert not rt.approvals["P1"][-1]


def test_result_and_audit(setup):
    rt, ctx, _ = setup
    reply = rt.invoke(ToolCall("read", "get_order", ORDER), ctx)
    assert reply["data"]["customer"] == {"email": "***", "access_token": "***"}
    assert [entry[1] for entry in rt.audit] == ["read", "read"]
    assert "sample@" not in repr(rt.audit) and rt.calls["get_order"] == 1


def test_visibility_and_execution(setup):
    rt, ctx, call = setup
    scoped = replace(ctx, allowed_tools=frozenset({"get_order"}))
    visible = model_tools(scoped)
    assert [x["name"] for x in visible] == ["get_order"]
    assert set(visible[0]) == {"name", "description", "parameters"}
    assert "订单" in visible[0]["description"]
    assert visible[0]["parameters"]["required"] == ["order_id"]
    blocked(rt, rt.invoke(call, scoped), "TOOL_NOT_ALLOWED")
    assert not rt.calls


def test_one_approval_one_write(setup):
    rt, ctx, call = setup
    first = rt.invoke(call, ctx)
    assert first["ok"] and rt.approvals["P1"][-1]
    again = rt.invoke(replace(call, id="c2"), replace(ctx, now=25))
    assert again["code"] == "ALREADY_ACCEPTED" and again["data"] == first["data"]
    assert again["tool_call_id"] == "c2"
    assert rt.invoke(call, replace(ctx, request_key="R2"))["action"] == "confirm"
    assert rt.invoke(replace(call, args=REQUEST | {"cents": 1}), ctx)["code"] == "KEY_CONFLICT"
    assert len(rt.receipts) == rt.calls["create_refund"] == 1


def test_unknown_write_and_read_retry(setup):
    rt, ctx, call = setup
    rt.lose_reply = rt.expire_read_once = True
    assert rt.invoke(call, ctx)["code"] == "TIMEOUT_UNKNOWN"
    assert rt.invoke(call, ctx)["code"] == "ALREADY_ACCEPTED"
    q = rt.invoke(ToolCall("r", "get_order", ORDER), ctx)
    assert q["data"]["balance"] == 29900
    assert rt.calls["create_refund"] == 1 and rt.calls["get_order"] == 2
