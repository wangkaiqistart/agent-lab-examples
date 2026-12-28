def loop(ask, tools, limit=2):
    history = [{"role": "user", "content": "北京气温？"}]
    for _ in range(limit):
        reply = ask(history.copy())
        history.append(reply)
        if "tool" not in reply:
            return reply["content"]
        result = tools[reply["tool"]](reply["city"])
        history.append({"role": "tool", "id": reply["id"], "content": result})
    raise RuntimeError("轮数用尽")

call = {"role": "assistant", "tool": "weather", "city": "北京", "id": "w1"}
tools = {"weather": lambda city: city + " 22℃"}

def model(history):
    print([m["role"] for m in history])
    if len(history) == 1:
        return call
    assert history[-1]["id"] == history[-2]["id"]
    return {"role": "assistant", "content": history[-1]["content"]}

answer = loop(model, tools)
assert answer == "北京 22℃"
requests = []
try:
    loop(lambda h: requests.append(len(h)) or call, tools)
except RuntimeError as exc:
    assert str(exc) == "轮数用尽" and requests == [1, 3]
else:
    raise AssertionError("缺少停止条件")
print(answer + "｜连续请求已停止")
