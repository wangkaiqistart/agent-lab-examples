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
    while history and history[0] <= now - 60:
        history.popleft()
    if len(history) >= 10:
        return 429, {"Retry-After": str(ceil(60 + history[0] - now))}
    history.append(now)
    calls.append((client, now))
    return 200, {"answer": "示例答复"}

for t in range(10):
    assert request("/chat", "A", t)[0] == 200
assert request("/chat", "A", 10) == (429, {"Retry-After": "50"})
assert len(calls) == 10 and request("/health", "A", 10)[0] == 200
assert request("/chat", "B", 10)[0] == 200
assert request("/chat", "A", 59)[0] == 429
assert request("/chat", "A", 60)[0] == 200
print("第 11 次 429｜其他客户端 200｜第 60 秒恢复")
