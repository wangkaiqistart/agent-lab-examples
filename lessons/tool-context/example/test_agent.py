from types import SimpleNamespace
from unittest.mock import MagicMock
from agent import Agent, ToolRegistry

model, used = MagicMock(), []
registry = ToolRegistry()
registry.register("read", lambda name: used.append(name) or "found")
registry.register("write", lambda name: used.append("write"), category="edit")
agent = Agent("demo", {}, registry, client=model)
agent.configure("read", "read")
action = '{"tool":"read","params":{"name":"guide"}}'
done = '{"done":true,"summary":"已完成"}'

def run(*replies, reason="stop"):
    model.chat.completions.create.side_effect = [
        SimpleNamespace(choices=[SimpleNamespace(finish_reason=reason, message=SimpleNamespace(content=raw))])
        for raw in replies
    ]
    return agent.run("读取指南")

assert run(action, done)["result"] == "已完成"
count = len(used)
repeat = run(action, action, action)
assert repeat["status"] == "repeated" and repeat["trace"][-1]["status"] == "skipped"
assert len(used) - count == 2
assert run("unexpected")["status"] == "invalid_response"
denied = run(action.replace("read", "write"), done)
assert denied["trace"][0]["status"] == denied["status"] == "rejected"
assert run(done)["status"] == "unverified"
before = len(used)
assert run(action, reason="length")["status"] == "incomplete"
for raw in ['{"done":true,"summary":" "}', '{"tool":"read","done":true,"summary":"已完成"}']:
    assert run(raw)["status"] == "invalid_response"
assert len(used) == before
assert "write" not in used
print("正常结束、重复、格式错误与权限检查通过")
