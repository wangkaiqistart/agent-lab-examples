"""复现工具调用的八种结果。运行 python scenarios.py 查看摘要，传 --json 可导出供核对的记录。

模型的提议由下面的脚本预设。可见工具、权限、回填、处理器次数与错误码由真实循环和
Runtime 产生。订单均为合成数据。JSON 只包含本实验允许展示的字段，不用于记录生产请求。
"""

import asyncio
import json
import sys

from conversation import chat, model_request, scripted
from tool_runtime import (
    ExecutionContext,
    ToolDefinition,
    ToolRuntime,
    TransientToolError,
    search_orders,
)

QUESTION = "我有哪些待处理订单？"
CASES = {
    "single": ("正常查询", QUESTION),
    "direct": ("直接回答", "待处理是什么意思？"),
    "hidden": ("无可见工具", QUESTION),
    "denied": ("越权提议", QUESTION),
    "repair": ("修正参数", QUESTION),
    "retry": ("原参重试", QUESTION),
    "mixed": ("部分超时", "待处理和已付款的订单分别有哪些？"),
    "output": ("输出异常", QUESTION),
}


def propose(call_id, status=None):
    """特意允许缺失筛选条件。序列化成功并不表示业务允许执行。"""
    args = {} if status is None else {"status": status}
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": "search_orders", "arguments": json.dumps(args)},
    }


def observations(messages):
    """提取实际写回下一轮的内容。这里解码合成订单，真实日志应按业务规则脱敏。"""
    return {
        message["tool_call_id"]: json.loads(message["content"])
        for message in messages
        if message["role"] == "tool"
    }


def explain(messages):
    """模拟模型读取观察后的回复。按原始 ID 对齐状态，避免把失败说成空列表。"""
    results = observations(messages)
    if (
        results.get("call_A", {}).get("error", {}).get("code") == "TIMEOUT"
        and "call_B" in results
    ):
        paid = results["call_B"]["orders"][0]["order_id"]
        return f"已付款订单有 {paid}。待处理查询超时，暂时无法确认。"
    last = json.loads(messages[-1]["content"])
    if "error" in last:
        return {
            "PERMISSION_DENIED": "没有读取权限，未查询订单。",
            "INVALID_OUTPUT": "返回数据未通过校验，暂时无法确认订单。",
        }[last["error"]["code"]]
    ids = "、".join(row["order_id"] for row in last["orders"])
    return f"待处理订单有 {ids}。" if ids else "未查到待处理订单。"


async def replay(case):
    """只改变一个情境。越权用例故意返回不可见的工具，验证运行时能独立拒绝它。"""
    title, question = CASES[case]
    allowed = case not in {"hidden", "denied"}
    ctx = ExecutionContext("u7", frozenset({"order:read"}) if allowed else frozenset())
    attempts = 0
    paid_returned = asyncio.Event()

    async def handler(args, context):
        nonlocal attempts
        attempts += 1
        if case == "retry" and attempts == 1:
            raise TransientToolError()
        if case == "mixed" and args.status == "pending":
            # 用信号保证 B 先完成，再注入超时。避免用机器快慢决定例子能否复现。
            await paid_returned.wait()
            raise TimeoutError()
        data = await search_orders(args, context)
        if case == "mixed":
            paid_returned.set()
        if case == "output":
            data["user_id"] = context.user_id
        return data

    # 混合示例关闭额外重试，便于只观察两个结果的归属。另一个场景专门演示重试。
    tool = ToolDefinition(handler=handler, max_retries=0 if case == "mixed" else 2)
    runtime = ToolRuntime(tool, backoff=0)
    requests = []

    async def ask(messages, tools):
        request = model_request(messages, tools)
        requests.append(request)
        if case == "direct":
            return {
                "role": "assistant",
                "content": "待处理表示订单仍在等待处理，无需读取个人订单。",
            }
        if case == "hidden":
            return await scripted(messages, tools)
        if messages[-1]["role"] == "tool":
            observed = json.loads(messages[-1]["content"])
            if case == "repair" and observed.get("error", {}).get("code") == "INVALID_ARGUMENT":
                # 用户原问题已给出状态。修正后使用新的调用编号，上一条错误仍留在历史里。
                return {"role": "assistant", "tool_calls": [propose("call_B", "pending")]}
            return {"role": "assistant", "content": explain(messages)}
        # denied 模拟旧消息或不可信回复仍提出已不可见的工具。Runtime 必须再次鉴权。
        calls = [propose("call_A", None if case == "repair" else "pending")]
        if case == "mixed":
            calls.append(propose("call_B", "paid"))
        return {"role": "assistant", "tool_calls": calls}

    messages = await chat(ask, runtime, ctx, question, parallel=case == "mixed")
    proposed = {
        call["id"]: json.loads(call["function"]["arguments"])
        for message in messages
        for call in message.get("tool_calls", [])
    }
    # 不用用户问题猜测是否执行。实际处理器计数与 Runtime 轨迹应当能够相互印证。
    return {
        "id": case,
        "title": title,
        "question": question,
        "visible": [t["function"]["name"] for t in requests[0].get("tools", [])],
        "choice": requests[0].get("tool_choice"),
        "rounds": len(requests),
        "proposed": proposed,
        "observed": observations(messages),
        "trace": runtime.trace,
        "attempts": attempts,
        "answer": messages[-1]["content"],
    }


async def collect():
    return [await replay(case) for case in CASES]


if __name__ == "__main__":
    records = asyncio.run(collect())
    if "--json" in sys.argv:
        print(json.dumps(records, ensure_ascii=False, indent=2))
    else:
        for row in records:
            codes = " ".join(f"{t['id']}={t['code']}" for t in row["trace"])
            print(row["title"], codes or "无调用", "处理器", row["attempts"], "次")
