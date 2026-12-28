"""历史可能残留空消息。对原列表做反向只读遍历，不改变会话状态。"""


def last_question(history: list[dict[str, object]]) -> str | None:
    """只读原列表，跳过空白和其他角色。
    历史容错与新请求的校验是两种职责。"""
    for message in reversed(history):
        if message.get("role") != "user":
            continue
        text = message.get("content")
        if isinstance(text, str) and text.strip():
            return text.strip()
    return None


history = [
    {"role": "user", "content": " 周五发版吗 "},
    {"role": "assistant", "content": "请提供版本号"},
    {"role": "user", "content": "   "},
]
assert last_question(history) == "周五发版吗"
assert last_question([]) is None
assert history[-1]["content"] == "   "
