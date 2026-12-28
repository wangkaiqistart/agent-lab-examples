from collections import defaultdict, deque
from math import ceil

windows = defaultdict(deque)
calls = []

def request(path, client, now):
    if path == "/health":
        return 200, {}
    if path != "/chat":
        return 404, {}
    history = windows[client]
    # 清理和重试提示用同一个到期时间，避免 60.3 - 60 略小于 0.3。
    while history and history[0] + 60 <= now:
        history.popleft()
    if len(history) >= 10:
        return 429, {"Retry-After": str(ceil(history[0] + 60 - now))}
    history.append(now)
    calls.append((client, now))
    return 200, {"answer": "示例答复"}

for t in range(10):
    assert request("/chat", "A", t)[0] == 200
assert request("/chat", "A", 10) == (429, {"Retry-After": "50"})
assert request("/health", "A", 10) == (200, {})
assert request("/missing", "A", 10) == (404, {})
assert len(calls) == 10 and list(windows["A"]) == list(range(10))
assert request("/chat", "B", 10)[0] == 200
assert request("/chat", "A", 59)[0] == 429
assert request("/chat", "A", 59.5) == (429, {"Retry-After": "1"})
assert request("/chat", "A", 60)[0] == 200
assert request("/chat", "A", 60.1) == (429, {"Retry-After": "1"})
assert request("/chat", "A", 61)[0] == 200
assert calls[10:] == [("B", 10), ("A", 60), ("A", 61)]
# 另一组独立时钟，从 0.3 秒开始计数。
for _ in range(10):
    assert request("/chat", "C", 0.3)[0] == 200
assert request("/chat", "C", 60.29) == (429, {"Retry-After": "1"})
assert request("/chat", "C", 60.3)[0] == 200
print("第 11 次 429｜其他客户端 200｜第 60 秒恢复")
