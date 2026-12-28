import re
from copy import deepcopy
from unittest import TestCase

test = TestCase()

def request(history, text):
    messages = [*deepcopy(history), {"role": "user", "content": text}]
    return {"model": "chat-demo", "messages": messages, "max_tokens": 120}

def fake(payload):
    users = [m["content"] for m in payload["messages"] if m["role"] == "user"]
    for text in reversed(users):
        numbers = re.findall(r"(?<![A-Za-z0-9_])[A-Z][0-9]+(?![A-Za-z0-9_])", text)
        if numbers:
            return numbers[0] if len(set(numbers)) == 1 else "请指定一笔订单"
    return "请提供订单号"

initial = [{"role": "system", "content": "提取需要查询的订单号。"}]
first = request(initial, "我要查 W17")
history = [*first["messages"], {"role": "assistant", "content": fake(first)}]
second = request(history, "它的状态呢？")
test.assertEqual([m["role"] for m in second["messages"]], ["system", "user", "assistant", "user"])
test.assertEqual(len(initial), 1)
test.assertEqual(len(first["messages"]), 2)
test.assertEqual(fake(second), "W17")
test.assertEqual(fake(request(history, "改查 W170")), "W170")
test.assertEqual(fake(request(initial, "帮我查W170的进度")), "W170")
for invalid in ("zW170", "W170x", "_W170_", "AW170", "2W170"):
    test.assertEqual(fake(request(initial, invalid)), "请提供订单号")
test.assertEqual(fake(request(history, "W17 和 A2 都要查")), "请指定一笔订单")
test.assertEqual(fake(request(initial, "它的状态呢？")), "请提供订单号")
print("第二次发送 4 条消息｜保留编号 W17｜省略历史需追问")
