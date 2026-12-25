"""离线查看一次工具选择前后，模型各能看到什么。运行 python model_select.py。

仅演示 Chat 消息和工具字段。用户问题固定，提议和回答由脚本生成，不调用在线模型。
程序实际执行可见性过滤、参数校验、授权、查单和消息回填，不在回答里预填订单数量。
"""

import asyncio
import json
from datetime import date

from conversation import chat, model_request
from day_orders import SEARCH_ORDERS, yesterday_call
from tool_runtime import ExecutionContext, ToolRuntime


async def run_order_agent(today: date, ctx: ExecutionContext):
    """同时保留两轮请求，便于检查提议和结果分别在哪一轮出现。"""
    runtime = ToolRuntime(SEARCH_ORDERS)
    question = "帮我查一下昨天创建、还没有支付的订单。"
    calendar = {"role": "system", "content": f"订单系统的业务日期是 {today.isoformat()}。"}
    requests = []

    async def ask(messages, tools):
        # chat 每轮从 Runtime 取得本用户可见的工具。日期可供模型理解，身份不进消息。
        request = model_request([calendar, *messages], tools)
        requests.append(request)

        if messages[-1]["role"] == "user":
            if not request.get("tools"):
                # 看不到工具就说明无法核实。没有查询过，不能回答“没有订单”。
                return {"role": "assistant", "content": "当前无法查询订单。"}
            # 固定问句的模拟提议。这里只序列化参数，尚未执行查询。
            call = yesterday_call(today)
            proposal = {
                "id": call.id,
                "type": "function",
                "function": {"name": call.name, "arguments": call.arguments_json},
            }
            return {"role": "assistant", "tool_calls": [proposal]}

        # 此例只有一条提议，chat 已校对原始编号。多条乱序结果的配对见 lookup_pair.py。
        result = json.loads(messages[-1]["content"])
        if "error" in result:
            answer = f"查询未成功（{result['error']['code']}），订单数量未核实。"
        else:
            # limit 只影响明细页长度。总数必须取自按当前用户和日期筛选后的 total。
            answer = f"昨天创建、尚未支付的订单有 {result['total']} 笔。"
        return {"role": "assistant", "content": answer}

    history = await chat(ask, runtime, ctx, question, limit=2)
    return {"requests": requests, "answer": history[-1]["content"], "trace": runtime.trace}


if __name__ == "__main__":
    user = ExecutionContext("u7", frozenset({"order:read"}))
    record = asyncio.run(run_order_agent(date(2026, 12, 3), user))
    # 只在这个合成样例中打印请求。真实订单和对话不应原样写入日志。
    print(json.dumps(record, ensure_ascii=False, indent=2))
