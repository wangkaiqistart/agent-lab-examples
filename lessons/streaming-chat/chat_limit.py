from collections import defaultdict, deque
from decimal import Decimal
from math import ceil
from unittest import TestCase

test = TestCase()

windows = defaultdict(deque)
calls = []

def request(path, client, now):
    if path == "/health":
        return 200, {}
    if path != "/chat":
        return 404, {}
    history = windows[client]
    # 按输入的十进制秒数算到期和等待，避免 64.01 - 4.01 略大于 60。
    now = Decimal(str(now))
    while history and history[0] + 60 <= now:
        history.popleft()
    if len(history) >= 10:
        return 429, {"Retry-After": str(ceil(history[0] + 60 - now))}
    history.append(now)
    calls.append((client, now))
    return 200, {"answer": "示例答复"}

for t in range(10):
    test.assertEqual(request("/chat", "A", t)[0], 200)
blocked = request("/chat", "A", 10)
test.assertEqual(blocked, (429, {"Retry-After": "50"}))
test.assertEqual(request("/health", "A", 10), (200, {}))
test.assertEqual(request("/missing", "A", 10), (404, {}))
test.assertEqual(len(calls), 10)
test.assertEqual(list(windows["A"]), list(range(10)))
other = request("/chat", "B", 10)
test.assertEqual(other[0], 200)
test.assertEqual(request("/chat", "A", 59)[0], 429)
test.assertEqual(request("/chat", "A", 59.5), (429, {"Retry-After": "1"}))
reopened = request("/chat", "A", 60)
test.assertEqual(reopened[0], 200)
test.assertEqual(request("/chat", "A", 60.1), (429, {"Retry-After": "1"}))
test.assertEqual(request("/chat", "A", 61)[0], 200)
test.assertEqual(calls[10:], [("B", 10), ("A", 60), ("A", 61)])
# 另一组独立时钟，从 0.3 秒开始计数。
for _ in range(10):
    test.assertEqual(request("/chat", "C", 0.3)[0], 200)
test.assertEqual(request("/chat", "C", 60.29), (429, {"Retry-After": "1"}))
test.assertEqual(request("/chat", "C", 60.3)[0], 200)
for _ in range(10):
    test.assertEqual(request("/chat", "D", 4.01)[0], 200)
for now, wait in [(4.01, "60"), (5.01, "59"), (63.01, "1")]:
    test.assertEqual(request("/chat", "D", now), (429, {"Retry-After": wait}))
test.assertEqual(request("/chat", "D", 64.01)[0], 200)
test.assertEqual(len(calls), 35)
state = "恢复" if reopened[0] == 200 else "仍限流"
print(f"第 11 次 {blocked[0]}｜其他客户端 {other[0]}｜第 60 秒{state}")
