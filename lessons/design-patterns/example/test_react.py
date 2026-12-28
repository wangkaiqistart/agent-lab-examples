from unittest.mock import MagicMock
from react import ReActAgent

model, uses = MagicMock(), []
agent = ReActAgent(model, {"read": lambda x: uses.append(x) or "ok"})
action = 'Action: read\nAction Input: {"x":"example"}'
model.chat.side_effect = [action] * 3
assert agent.run("read")["status"] == "repeated_action"
assert len(uses) == 2
model.chat.side_effect = [action, "Final Answer: done"]
assert agent.run("again")["answer"] == "done"
model.chat.side_effect = ["Final Answer: "]
assert agent.run("empty")["status"] == "invalid_response"
for malformed in ("Action: read", "Action: read\nAction Input: []",
                  "Final Answer: done\nAction: read"):
    model.chat.side_effect = [malformed]
    assert agent.run("bad")["status"] == "invalid_response"
assert uses == ["example"] * 3

from unittest.mock import patch
model.chat.side_effect = [action]
with patch("react.time.monotonic", side_effect=[0, 0, 121]):
    assert agent.run("slow")["status"] == "timeout"
assert len(uses) == 3

from planning import PlanningAgent
planner = PlanningAgent(model, {})
model.chat.side_effect = ["步骤1: 查签收记录\n步骤2: 发通知", {"status": "plan_needs_update"},
                          "步骤2: 补回单\n步骤3: 再核对", "已补", "已核对"]
result = planner.run("核对签收")
assert result["status"] == "success" and result["steps"] == len(result["results"]) == 3
assert [s["plan"] for s in result["results"]] == ["步骤1: 查签收记录", "步骤2: 补回单", "步骤3: 再核对"]
model.chat.side_effect = ["步骤1: 查", {"status": "plan_needs_update"}, "步骤2: 再查"]
assert planner.run("核对签收", max_steps=1)["status"] == "max_steps"
model.chat.side_effect = ["没有计划"]
assert planner.run("查")["status"] == "invalid_plan"
print("相同请求第三次已拦截，重新规划后只执行新步骤")
