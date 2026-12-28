from unittest.mock import MagicMock, patch
from budget import BudgetAwareAgent, TokenBudget, validate_messages

class Counter:
    def encode(self, text):
        return list(text)

history = [{"role": "system", "content": "规则"}, {"role": "user", "content": "任务"}]
for i in range(5):
    calls = [{"id": str(i), "function": {"name": "read", "arguments": "{}"}}]
    history.append({"role": "assistant", "content": "", "tool_calls": calls})
    history.append({"role": "tool", "tool_call_id": str(i), "content": "已读取"})

with patch("tiktoken.encoding_for_model", return_value=Counter()):
    for invalid in (False, True, 0, -1, 3.5, float("nan")):
        try:
            TokenBudget(max_tokens=invalid)
        except ValueError:
            continue
        raise AssertionError("非法上限被接受")
    budget = TokenBudget(max_tokens=10)
    assert budget.count([{"role": "assistant", "tool_calls": calls}]) == 2
    compressed = budget.compress(history)
    assert compressed[:2] == history[:2]
    pending = set()
    for row in compressed:
        if row["role"] == "tool":
            pending.remove(row["tool_call_id"])
        else:
            pending.update(x["id"] for x in row.get("tool_calls", []))
    assert not pending
    validate_messages(compressed)
    assert len(compressed) < len(history)
    assert budget.check([{"content": "x" * 7}])["status"] == "warning"
    assert budget.check([{"content": "x" * 9}])["status"] == "critical"
    a, b = calls[0], dict(calls[0], id="b")
    group = history[:2] + [{"role": "assistant", "tool_calls": [a, b]}]
    group += [dict(history[-1], tool_call_id="b"), history[-1]]
    validate_messages(group)
    for bad in (group[:-1], group + group[-1:], group + history[:1],
                group[:-1] + [dict(history[-1], tool_call_id="x")]):
        try:
            validate_messages(bad)
        except ValueError:
            continue
        raise AssertionError("历史不应通过")
    model = MagicMock()
    assert BudgetAwareAgent(model, {}, max_tokens=2).run("任务") == "budget_exceeded"
    assert not model.chat.called
    read = MagicMock(return_value="已读")
    agent = BudgetAwareAgent(model, {"read": read})
    model.chat.return_value = {"role": "assistant", "tool_calls": calls * 2}
    assert agent.run("一次") == "invalid_call_id"
    model.chat.return_value = {"role": "user", "tool_calls": calls}
    assert agent.run("角色") == "invalid_response"
    bad = {"id": "later", "function": {"name": "missing", "arguments": "{}"}}
    model.chat.return_value = {"role": "assistant", "tool_calls": [*calls, bad]}
    assert agent.run("名字") == "invalid_arguments"
    bad = {"id": "later", "function": {"name": "lookup", "arguments": "{}"}}
    model.chat.return_value = {"role": "assistant", "tool_calls": [*calls, bad]}
    def lookup(city):
        return city
    pair = BudgetAwareAgent(model, {"read": read, "lookup": lookup})
    assert pair.run("第二项缺少城市") == "invalid_arguments"
    for raw in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', '{"x":1e500}'):
        bad = {"id": "later", "function": {"name": "read", "arguments": raw}}
        model.chat.return_value = {"role": "assistant", "tool_calls": [*calls, bad]}
        assert agent.run("坏参数") == "invalid_arguments"
    read.assert_not_called()
    model.chat.return_value = {"role": "assistant", "tool_calls": calls}
    assert agent.run("跨轮") == "invalid_call_id"
    read.assert_called_once()
print("消息仍配对，预算不足时未调用模型")
