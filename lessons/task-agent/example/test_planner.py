from types import SimpleNamespace
from unittest.mock import MagicMock
from planner_loop import Agent
from basic_loop import read_file, search_web


def reply(text, reason="stop"):
    choice = SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=reason)
    return SimpleNamespace(choices=[choice])


client = MagicMock()
read = MagicMock(side_effect=read_file)
agent = Agent("test", {"search": search_web, "read": read}, client)
search = reply("<tool>search</tool><params>配置</params>")
action = reply("<tool>read</tool><params>config</params>")
done = reply("<done>local</done>")


def run(*turns):
    client.chat.completions.create.side_effect = [reply("先查再读"), *turns]
    return agent.run("查配置", max_steps=len(turns))


mixed = reply("<tool>search</tool><params>配置</params>")
mixed.choices[0].message.function_call = {"name": "search"}
assert "未完成" in run(mixed, action, done)
read.assert_not_called()
for bad in [done, reply("<done>未结束"), reply("<tool>read</tool>"),
            reply("<tool>search</tool><params>配置</params>", "length"),
            reply("<tool>write</tool><params>config</params>")]:
    assert "未完成" in run(bad)
assert "未完成" in run(search, reply("<tool>read</tool><params>notes</params>"), done)
agent.tools["search"] = lambda query: "notes"
assert "未完成" in run(search, reply("<tool>read</tool><params>notes</params>"),
                      reply("<done>示例说明</done>"))
assert agent.working_memory[-1]["result"] == "notes" and "error" in agent.working_memory[-1]
agent.tools["search"] = search_web
read.assert_not_called()
assert "未在 2 步内完成" in run(search, action)
assert "未完成" in run(search, action, reply("<done>production</done>"))
assert run(search, action, done) == "local"
assert len(agent.working_memory) == 2 and read.call_count == 3
assert "未完成" in run(done) and not agent.working_memory
for failure in [TimeoutError(), " "]:
    read.side_effect = [failure]
    assert "未完成" in run(search, action, done)
    assert "error" in agent.working_memory[-1]
assert read.call_count == 5
print("校验通过：先定位再读取，仅采纳本次运行的配置值")
