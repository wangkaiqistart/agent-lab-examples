from types import SimpleNamespace
from unittest.mock import MagicMock
import json
from agent import Agent, ToolRegistry

model, used = MagicMock(), []
registry = ToolRegistry()
def read(name):
    used.append(name)
    if name == "timeout":
        raise TimeoutError()
    return "found" if name != "empty" else " "


registry.register("read", read)
registry.register("write", lambda name: used.append("write"), category="edit")
agent = Agent("demo", {}, registry, client=model)
agent.configure("read", "read")
action = '{"tool":"read","params":{"name":"guide"}}'
done = '{"done":true,"summary":"已完成"}'

def run(*replies, reason="stop", legacy=None, **options):
    model.chat.completions.create.side_effect = [
        SimpleNamespace(choices=[SimpleNamespace(finish_reason=reason,
            message=SimpleNamespace(content=raw, function_call=legacy))])
        for raw in replies
    ]
    return agent.run("读取指南", **options)

assert run(action, done, legacy={})["status"] == "incomplete" and not used
completed = run(action, done)
assert completed["result"] == "已完成" and completed["evidence"] == "found"
assert run(action.replace("guide", "other"), done)["status"] == "unverified"
assert run(action.replace("guide", "timeout"), done)["status"] == "error"
assert run(action, max_steps=1)["status"] == "max_steps_reached"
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
assert run('{"tool":"read","tool":"write","params":{"name":"guide"}}')["status"] == "invalid_response"
for value in ("NaN", "Infinity", "-Infinity", "1e500"):
    request = '{"tool":"read","params":{"name":' + value + '}}'
    assert run(request, done)["status"] == "invalid_response"
for value in (None, False, 123, [], "", " ", {}, ["a"]):
    request = json.dumps({"tool": "read", "params": {"name": value}})
    assert run(request, done)["status"] == "rejected"
for params in ({}, {"name": "guide", "extra": "x"}):
    request = json.dumps({"tool": "read", "params": params})
    assert run(request, done)["status"] == "rejected"
assert run(action, char_limit=1)["status"] == "budget_exceeded"
assert len(used) == before
assert "write" not in used
agent.configure("读空文件", "read")
assert run(action.replace("guide", "empty"), done, target="empty")["status"] == "unverified"
print("已核对目标、回执、截断、预算、重复和授权")
