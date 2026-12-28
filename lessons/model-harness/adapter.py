def read_text(data):
    if "choices" in data:
        choices = data["choices"]
        if not choices or choices[0].get("finish_reason") != "stop":
            raise ValueError("Chat 未正常结束")
        message = choices[0].get("message", {})
        if message.get("refusal") or message.get("tool_calls"):
            raise ValueError("拒答或工具请求需单独处理")
        text = message.get("content")
    else:
        if data.get("status") != "completed":
            raise ValueError("Responses 未正常结束")
        parts = []
        for item in data.get("output", []):
            if item.get("type") == "reasoning":
                continue
            if item.get("type") != "message":
                raise ValueError("存在其他输出项")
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
assert read_text(chat) == read_text(response) == answer

chat["choices"][0]["finish_reason"] = "length"
for bad in (
    chat,
    {"status": "incomplete", "output": [message]},
    {"status": "completed", "output": []},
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
