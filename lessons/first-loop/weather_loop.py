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
cities = []


def weather(city):
    cities.append(city)
    return city + " 22℃"


def model(history):
    print([m["role"] for m in history])
    if len(history) == 1:
        return call
    assert [m["role"] for m in history] == ["user", "assistant", "tool"]
    assert history[-1]["id"] == history[-2]["id"]
    return {"role": "assistant", "content": history[-1]["content"]}


answer = loop(model, {"weather": weather})
assert answer == "北京 22℃" and cities == ["北京"]
cooler = loop(model, {"weather": lambda city: city + " 16℃"})
assert cooler == "北京 16℃"
requests = []


def repeat(history):
    requests.append(len(history))
    return dict(call, id=f"w{len(requests)}")


try:
    loop(repeat, {"weather": weather})
except RuntimeError as exc:
    assert str(exc) == "轮数用尽" and requests == [1, 3]
    assert cities == ["北京"] * 3
else:
    raise AssertionError("缺少停止条件")
print(answer + "｜连续请求已停止")
