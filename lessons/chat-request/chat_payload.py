from copy import deepcopy

def request(history, text):
    messages = [*deepcopy(history), {"role": "user", "content": text}]
    return {"model": "chat-demo", "messages": messages, "max_tokens": 120}

def fake(payload):
    users = [m["content"] for m in payload["messages"] if m["role"] == "user"]
    return "W17" if any("W17" in text for text in users) else "请提供订单号"

initial = [{"role": "system", "content": "提取需要查询的订单号。"}]
first = request(initial, "我要查 W17")
history = [*first["messages"], {"role": "assistant", "content": fake(first)}]
second = request(history, "它的状态呢？")
assert [m["role"] for m in second["messages"]] == ["system", "user", "assistant", "user"]
assert len(initial) == 1 and len(first["messages"]) == 2
assert fake(second) == "W17"
assert fake(request(initial, "它的状态呢？")) == "请提供订单号"
print("第二次发送 4 条消息｜保留编号 W17｜省略历史需追问")
