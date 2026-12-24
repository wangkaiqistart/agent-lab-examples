"""只观察模型已经提议工具调用之后的那一轮。调用日期可注入，测试不依赖本机时区。"""

from datetime import date


async def roundtrip(runtime, call, ctx, question, today=None):
    """结果写入历史时先保留 assistant 请求，再追加对应的 tool 消息。
    验证模型输入不泄露内部状态。"""
    proposal = {
        "id": call.id,
        "type": "function",
        "function": {"name": call.name, "arguments": call.arguments_json},
    }
    messages = [
        {"role": "system", "content": f"今天是 {today or date.today()}"},
        {"role": "user", "content": question},
        {"role": "assistant", "tool_calls": [proposal]},
    ]
    # 拒绝结果也要回填，下一轮才能知道具体缺了什么。
    messages.append(await runtime.execute(call, ctx))
    return messages
