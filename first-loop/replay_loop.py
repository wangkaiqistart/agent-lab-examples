"""在本目录运行。仅重放固定输入，不连接模型。"""

import asyncio
import contextlib
import io
import json
import sys
from unittest.mock import patch

import agent_loop_demo as demo
import eval_runner as evaluation


def call(name, **args):
    return json.dumps(dict(type="tool_call", name=name, arguments=args))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_receipt(message, name):
    """检查纯文本适配器实际送到下一轮的消息。"""
    prefix = f"Tool result for {name}: "
    require(message["role"] == "user" and message["content"].startswith(prefix), "缺少回填")
    return json.loads(message["content"][len(prefix) :])


def scripted_reply(messages):
    """只预设第一轮要调用的工具。第二轮必须从收到的回执取值。"""
    if len(messages) == 1:
        if "天气" in messages[0]["content"]:
            return call("get_weather", city="北京")
        return call("run_python", code="print(12 * 12)")
    name = json.loads(messages[-2]["content"])["name"]
    details = read_receipt(messages[-1], name)
    if name == "get_weather":
        return details["city"] + details["weather"]
    require(details["ok"], "计算失败")
    return details["stdout"].strip()


def check_case(case, result, turns):
    """先查调用参数，再查发回的结果。两项都由用例独立核对。"""
    calls = result["tool_calls"]
    require(len(calls) == 1 and len(turns) == 2, "每题应询问两次，只用一次工具")
    action = calls[0]
    name = case["expect_tool"]
    require(action["name"] == name, "工具名称不符")
    expected = {"get_weather": {"city": "北京"}, "run_python": {"code": "print(12 * 12)"}}
    require(action["arguments"] == expected[name], "固定回放参数不一致")
    details = read_receipt(turns[1][-1], name)
    answer = result["final_answer"]
    if name == "get_weather":
        require(
            details == {"city": "北京", "weather": "晴", "temperature_c": 27}
            and answer == "北京晴",
            "天气与回答不符",
        )
    else:
        require(
            details["ok"] and details["stdout"].strip() == answer == "144",
            "计算与回答不符",
        )


async def replay(report):
    """记录每次请求的文本快照，让同一条循环跑两道题。"""
    cases = evaluation.load_cases()
    history = []

    async def respond(messages, **kwargs):
        history.append(demo.to_llm(messages))
        return scripted_reply(history[-1])

    with patch.object(demo, "llm_complete", respond):
        original = demo.agent_loop

        async def verify(question, **kwargs):
            case = cases[len(report["cases"])]
            require(question == case["input"], "输入不符")
            start = len(history)
            result = await original(question, **kwargs)
            item = {"tool": case["expect_tool"], "answer": result["final_answer"], "ok": False}
            report["cases"].append(item)
            check_case(case, result, history[start:])
            item["ok"] = True
            return result

        with patch.object(evaluation, "agent_loop", verify):
            await evaluation.main()
        require(len(report["cases"]) == len(cases) == 2, "用例数量异常")

        print("回填通过，模型替身共调用 4 次")
    malformed = '{"type":"tool_call","name":"get_weather"}'
    with patch.object(demo, "llm_complete", return_value=malformed):
        bad = await demo.agent_loop(cases[0]["input"], verbose=False, strict=False)
        require(not bad["tool_calls"] and bad["final_answer"].startswith("{"), "缺参数分支变化")
        print("宽松解析反例：缺少 arguments 时按文本退出")
    with patch.object(demo, "llm_complete", return_value=call("missing")):
        try:
            await demo.agent_loop("未知工具", verbose=False)
        except KeyError as exc:
            require(exc.args == ("missing",), "非预期键名")
            print("未注册工具触发 KeyError")
        else:
            raise AssertionError("未观察到 KeyError")
    failure = await demo.run_python_tool({"code": "print(1 / 0)"})
    require(failure["details"]["error_type"] == "runtime_error", "除零分类不符")
    print("除零归类为 runtime_error")
    require(
        evaluation.arguments_match_contains(
            {"arguments": {"code": "print(12 * 1)"}}, cases[1]["expect_arguments_contains"]
        ),
        "原评测已能识别反例，请核对版本",
    )
    print("反例通过参数检查，仍需核对实际输出")


if __name__ == "__main__":
    report = {"cases": [], "ok": False}
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            asyncio.run(replay(report))
        report["ok"] = True
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
    print(log.getvalue(), file=sys.stderr, end="")
    print(json.dumps(report, ensure_ascii=False))
    sys.exit(0 if report["ok"] else 1)
