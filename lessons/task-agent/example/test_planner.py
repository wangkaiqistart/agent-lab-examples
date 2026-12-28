from types import SimpleNamespace
from unittest.mock import MagicMock
from planner_loop import Agent


def reply(text, reason="stop"):
    choice = SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=reason)
    return SimpleNamespace(choices=[choice])


def run(*turns):
    client = MagicMock()
    client.chat.completions.create.side_effect = [reply("读取文件"), *turns]
    return Agent("demo", {"read": read}, client).run("查配置", max_steps=len(turns))


read = MagicMock(return_value="local")
action = reply("<tool>read</tool><params>config</params>")
done = reply("<done>查到 local</done>")
for bad in [done, reply("<done>未结束"), reply("<tool>read</tool>"),
            reply("<tool>read</tool><params>config</params>", "length"),
            reply("<tool>write</tool><params>config</params>")]:
    assert "未完成" in run(bad)
read.assert_not_called()
assert "未在 1 步内完成" in run(action)
assert run(action, done) == "查到 local"
assert read.call_count == 2
print("不完整指令、提前结束、未知工具、步数上限和正常收尾均已核对")
