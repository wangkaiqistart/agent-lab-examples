"""读取本地期望，分别核对动作和回答。在线对照需要主动开启。"""

import asyncio
import json
from pathlib import Path

from agent_loop_demo import agent_loop


def load_cases():
    return json.loads(Path(__file__).with_name("eval_cases.json").read_text(encoding="utf-8"))


def find_matching_tool_call(tool_calls, tool_name):
    return next((c for c in tool_calls if c.get("name") == tool_name), None)


def arguments_match_exact(call, expected_arguments):
    args = call["arguments"]
    return all(args.get(k) == v for k, v in expected_arguments.items())


def arguments_match_contains(call, expected_arguments_contains):
    """反例：重复出现的片段会命中字符串的同一处。不能用来替代结果断言。"""
    return all(
        piece in call["arguments"].get(field, "")
        for field, fragments in expected_arguments_contains.items()
        for piece in fragments
    )


async def main():
    for case in load_cases():
        result = await agent_loop(case["input"], verbose=False)
        action = find_matching_tool_call(result["tool_calls"], case["expect_tool"])
        if not action or not arguments_match_exact(action, case.get("expect_arguments", {})):
            raise ValueError("工具或参数不符")
        if not arguments_match_contains(action, case.get("expect_arguments_contains", {})):
            raise ValueError("缺少指定参数片段")
        if not all(s in result["final_answer"] for s in case["expect_answer_contains"]):
            raise ValueError("回答缺少预期信息")
        receipts = [r for r in result["tool_results"] if r["toolCallId"] == action["id"]]
        if len(receipts) != 1 or receipts[0]["details"].get("ok") is False:
            raise ValueError("缺少成功回执")


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--online"]:
        asyncio.run(main())
    else:
        from replay_loop import replay

        asyncio.run(replay({"cases": []}))
