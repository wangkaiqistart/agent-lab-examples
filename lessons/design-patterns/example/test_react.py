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
for raw in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', '{"x":1e500}'):
    model.chat.side_effect = ["Action: read\nAction Input: " + raw, "Final Answer: done"]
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
                          "步骤2: 补回单\n步骤3: 再核对",
                          {"status": "ok", "output": "已补"},
                          {"status": "ok", "output": "已核对"}]
result = planner.run("核对签收")
assert result["status"] == "success" and result["steps"] == len(result["results"]) == 3
assert [s["plan"] for s in result["results"]] == ["步骤1: 查签收记录", "步骤2: 补回单", "步骤3: 再核对"]
model.chat.side_effect = ["步骤1: 查", {"status": "plan_needs_update"}, "步骤2: 再查"]
assert planner.run("核对签收", max_steps=1)["status"] == "max_steps"
model.chat.side_effect = ["没有计划"]
assert planner.run("查")["status"] == "invalid_plan"
print("相同请求第三次已拦截，重新规划后只执行新步骤")

from types import SimpleNamespace as NS
from reflection import ReflectiveAgent
from function_calling import agent_with_function_calling
from multi_agent import MultiAgentOrchestrator


writer, critic = MagicMock(), MagicMock()
writer.chat.side_effect = ["草稿", "含迁移说明"]
critic.chat.side_effect = ["漏了过渡期", "<done>"]
r = ReflectiveAgent(writer, critic).run("起草")
assert r["answer"] == "含迁移说明" and len(r["history"]) == 2
writer.chat.side_effect = ["原稿", "<done>"]
assert ReflectiveAgent(writer).run("自查")["answer"] == "原稿"
writer.chat.side_effect = ["原稿", "漏项", "原稿"]
assert ReflectiveAgent(writer).run("自查")["status"] == "unchanged"
writer.chat.side_effect = ["原稿", "补版本"]
assert ReflectiveAgent(writer, max_self_correct=0).run("复核")["status"] == "limit"


def weather_call(key, city):
    import json
    fn = NS(name="get_weather", arguments=json.dumps({"city": city}))
    return NS(id=key, type="function", function=fn)


def response(calls, reason, content=None):
    msg = NS(tool_calls=calls, content=content, model_dump=lambda **kw: {"role": "assistant", "tool_calls": calls})
    return NS(choices=[NS(message=msg, finish_reason=reason)])


client = MagicMock()
send = client.chat.completions.create
weather = MagicMock(side_effect={"北京": 15, "杭州": 21}.__getitem__)
calls = [weather_call("a", "北京"), weather_call("b", "杭州")]
mixed = response(calls, "tool_calls")
mixed.choices[0].message.function_call = {"name": "weather"}
for bad in [mixed, response(calls, "length"), response([calls[0]] * 2, "tool_calls"),
            response([calls[0], weather_call("b", " ")], "tool_calls")]:
    send.side_effect = [bad]
    try:
        agent_with_function_calling("两地天气", client, weather)
    except ValueError:
        continue
    raise AssertionError("整批校验没有生效")
invalid = weather_call("c", "北京")
invalid.function.arguments = '{"city":"北京","city":"杭州"}'
send.side_effect = [response([calls[0], invalid], "tool_calls")]
try:
    agent_with_function_calling("两地天气", client, weather)
except ValueError:
    pass
else:
    raise AssertionError("重复的城市参数不应执行")
weather.assert_not_called()
send.side_effect = [response(calls, "tool_calls"), response(None, "stop", "杭州温度较高")]
assert agent_with_function_calling("两地天气", client, weather) == "杭州温度较高"
a, b = send.call_args.kwargs["messages"][-2:]
assert a["tool_call_id"] == "a" and "北京" in a["content"]
assert b["tool_call_id"] == "b" and "杭州" in b["content"]
assert weather.call_count == 2

team = {key: MagicMock() for key in ("代码", "权限", "架构")}
team["权限"].run.side_effect = TimeoutError()
team["代码"].run.return_value = "文件 A 新增字段"
team["架构"].run.return_value = "接口说明仍为旧版"
merge = MagicMock()
merge.chat.return_value = "待核权限"
group = MultiAgentOrchestrator(team, merge)
partial = group.run_parallel("版本复查")
assert set(partial["individual_results"]) == {"代码", "架构"}
assert partial["errors"] == {"权限": "TimeoutError"}
assert "权限" in merge.chat.call_args.args[0][1]["content"]
assert group.run_parallel("只查权限", ["权限"])["merged"] is None
merge.chat.assert_called_once()
# 工具回执进入下一轮。模型给出的最终答案仍然需要和实际证据核对。
model.chat.side_effect = [action, "Final Answer: 已读"]
assert agent.run("复查")["answer"] == "已读"
assert model.chat.call_args.args[0][-1] == {"role": "user", "content": "Observation: ok"}
model.chat.side_effect = [action]
assert ReActAgent(model, agent.tools, max_steps=1).run("一次")["status"] == "max_steps_reached"
# 把超时放在最后一轮，否则下一轮的时限检查也能掩盖漏检。
model.chat.side_effect = [action]
with patch("react.time.monotonic", side_effect=[0, 0, 1, 2]):
    late = ReActAgent(model, agent.tools, max_steps=1, timeout_sec=2).run("工具晚到")
assert late["status"] == "timeout" and late["trace"][0]["observation"] == "ok"
assert len(uses) == 6
model.chat.side_effect = [action, "Final Answer: 缺少数据"]
broken = MagicMock(side_effect=LookupError("内部详情"))
failed = ReActAgent(model, {"read": broken}).run("找记录")
assert failed["trace"][0]["observation"] == "工具失败：LookupError"
broken.assert_called_once_with(x="example")

for bad in ["没读到内容", {}, {"status": "ok", "output": "  "}, {"status": "failed"}]:
    model.chat.side_effect = ["步骤1: 查签收", bad]
    result = planner.run("核对签收")
    assert result["status"] == "failed" and result["steps"] == 1
model.chat.side_effect = ["步骤1: 查签收", {"status": "plan_needs_update"}, ""]
assert planner.run("再查")["status"] == "invalid_plan"

# 此处让任务真的停在等待中，模拟未返回的角色。
from threading import Event
release = Event()
slow = MagicMock()
slow.run.side_effect = lambda task: "迟到的意见" if release.wait(2) else "已结束"
try:
    pending = MultiAgentOrchestrator({"权限": slow}, merge)
    timed = pending.run_parallel("核对", timeout_sec=0.05)
    assert timed == {"individual_results": {}, "errors": {"权限": "TimeoutError"}, "merged": None}
    merge.chat.assert_called_once()
finally:
    release.set()
print("草稿复核、工具配对和并行合并均通过")
