def read_text(data):
    if "choices" in data:
        choices = data["choices"]
        if not choices or choices[0].get("finish_reason") != "stop":
            raise ValueError("Chat 未正常结束")
        message = choices[0].get("message", {})
        if message.get("refusal") or message.get("tool_calls") or message.get("function_call") is not None:
            raise ValueError("拒答或工具请求需单独处理")
        text = message.get("content")
    else:
        if data.get("status") != "completed":
            raise ValueError("Responses 未正常结束")
        parts = []
        for item in data.get("output", []):
            if item.get("type") == "reasoning":
                continue
            if item.get("type") != "message" or item.get("status", "completed") != "completed":
                raise ValueError("存在其他输出项或消息未完成")
            for part in item.get("content", []):
                if part.get("type") != "output_text" or not isinstance(part.get("text"), str):
                    raise ValueError("拒答或缺少正文")
                parts.append(part["text"])
        text = "".join(parts)
    if not isinstance(text, str) or not text.strip():
        raise ValueError("缺少正文")
    return text


answer = "建议转账号组"
chat = {"choices": [{"finish_reason": "stop", "message": {"content": answer}}]}
message = {"type": "message", "content": [{"type": "output_text", "text": answer}]}
response = {"status": "completed", "output": [message]}
chat_text = read_text(chat)
response_text = read_text(response)
assert chat_text == response_text == answer
pieces = [{"type": "output_text", "text": part} for part in ("建议转", "账号组")]
split = [{"type": "reasoning"}, {"type": "message", "content": pieces}]
joined = read_text({"status": "completed", "output": split})
assert joined == answer
chat["choices"][0]["finish_reason"] = "length"
for bad in (
    chat,
    {"choices": [{"finish_reason": "stop", "message": {"content": answer, "refusal": "无法回复"}}]},
    {"choices": [{"finish_reason": "stop", "message": {"content": answer, "function_call": {"name": "assign"}}}]},
    {"choices": [{"finish_reason": "stop", "message": {"content": answer, "function_call": {}}}]},
    {"status": "incomplete", "output": [message]},
    {"status": "completed", "output": []},
    {"status": "completed", "output": [dict(message, status="incomplete")]},
    {"status": "completed", "output": [message, dict(message, status="in_progress")]},
    {"status": "completed", "output": [message, {"type": "function_call"}]},
    {"status": "completed", "output": [message, {"type": "message", "content": [{"type": "refusal"}]}]},
    {"choices": [{"finish_reason": "stop", "message": {"content": "  "}}]},
    {"choices": [{"finish_reason": "stop", "message": {"content": answer, "tool_calls": [{}]}}]},
):
    try:
        read_text(bad)
    except ValueError:
        continue
    raise AssertionError("非完整文本进入下一步")
print("两种回执一致，截断已拒绝")
