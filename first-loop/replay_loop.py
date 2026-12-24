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


async def replay(report):
    """先收集每轮入参快照，再把天气和乘法两组预设回复交给真实循环。
    最终答案和工具入参分别校验。"""
    cases = evaluation.load_cases()
    script = iter(
        [
            call("get_weather", city="北京"),
            "北京晴",
            call("run_python", code="print(12 * 12)"),
            "144",
        ]
    )
    history = []

    async def respond(messages, **kwargs):
        history.append(demo.to_llm(messages))
        return next(script)

    with patch.object(demo, "llm_complete", respond):
        original = demo.agent_loop

        async def verify(question, **kwargs):
            index = len(report["cases"])
            case = cases[index]
            result = await original(question, **kwargs)
            calls = result["tool_calls"]
            answer = result["final_answer"]
            item = {"tool": case["expect_tool"], "answer": answer, "ok": False}
            report["cases"].append(item)
            require(question == case["input"] and len(calls) == 1, "输入或工具调用次数异常")
            action = calls[0]
            require(action["name"] == case["expect_tool"], "工具名称不符")
            require(
                all(word in answer for word in case["expect_answer_contains"]), "答案关键词不符"
            )
            require(
                evaluation.arguments_match_exact(action, case.get("expect_arguments", {}))
                and evaluation.arguments_match_contains(
                    action, case.get("expect_arguments_contains", {})
                ),
                "原评测参数要求未满足",
            )
            require(
                action["arguments"] == [{"city": "北京"}, {"code": "print(12 * 12)"}][index],
                "固定回放参数不一致",
            )
            require(len(history) == (index + 1) * 2, "每题应调用模型两次")
            i = len(history) - 1
            name = case["expect_tool"]
            message = history[i][-1]
            prefix = f"Tool result for {name}: "
            require(
                message["role"] == "user" and message["content"].startswith(prefix), "缺少回填"
            )
            details = json.loads(message["content"][len(prefix) :])
            if i == 1:
                require(
                    details["city"] == "北京"
                    and details["weather"] == "晴"
                    and details["temperature_c"] == 27
                    and answer == details["city"] + details["weather"],
                    "天气与回答不符",
                )
            else:
                require(
                    details["ok"] and details["stdout"].strip() == answer == "144",
                    "计算与回答不符",
                )
            item["ok"] = True
            return result

        with patch.object(evaluation, "agent_loop", verify):
            await evaluation.main()
        require(len(report["cases"]) == len(cases) == 2, "用例数量异常")

        print("回填通过，模型替身共调用 4 次")
        script = iter(['{"type":"tool_call","name":"get_weather"}'])
        bad = await demo.agent_loop(cases[0]["input"], verbose=False)
        require(not bad["tool_calls"] and bad["final_answer"].startswith("{"), "缺参数分支变化")
        print("缺少 arguments 时按文本退出")
        script = iter([call("missing")])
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
