from unittest.mock import MagicMock, patch
from budget import BudgetAwareAgent, TokenBudget

class Counter:
    def encode(self, text):
        return list(text)

history = [{"role": "system", "content": "规则"}, {"role": "user", "content": "任务"}]
for i in range(5):
    calls = [{"id": str(i), "function": {"name": "read", "arguments": "{}"}}]
    history.append({"role": "assistant", "content": "", "tool_calls": calls})
    history.append({"role": "tool", "tool_call_id": str(i), "content": "已读取"})

with patch("tiktoken.encoding_for_model", return_value=Counter()):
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
    model = MagicMock()
    assert BudgetAwareAgent(model, {}, max_tokens=2).run("任务") == "budget_exceeded"
    assert not model.chat.called
    read = MagicMock(return_value="已读")
    agent = BudgetAwareAgent(model, {"read": read})
    model.chat.return_value = {"role": "assistant", "tool_calls": calls * 2}
    assert agent.run("一次") == "invalid_call_id"
    read.assert_not_called()
    model.chat.return_value = {"role": "assistant", "tool_calls": calls}
    assert agent.run("跨轮") == "invalid_call_id"
    read.assert_called_once()
print("消息仍配对，预算不足时未调用模型")
