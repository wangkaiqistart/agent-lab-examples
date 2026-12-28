from collections import Counter

# 每行代表一次模型回复，最后一列是同一回复中的工具请求。
replies = [
    ("复测登录", "A", ["读登录测试", "读过期测试"]),
    ("复测登录", "A", []),
    ("复测登录", "B", []),
]
turns, tools = Counter(), Counter()
for session, run, calls in replies:
    turns[session, run] += 1
    tools[session, run] += len(calls)

assert turns["复测登录", "A"] == 2 and tools["复测登录", "A"] == 2
assert turns["复测登录", "B"] == 1 and tools["复测登录", "B"] == 0
assert len({s for s, _ in turns}) == 1 and len(turns) == 2
print("1 个会话｜2 次运行｜各有 2、1 轮")
