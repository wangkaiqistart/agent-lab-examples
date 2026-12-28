"""本地替身记录发送内容，特意让缺失历史的请求拿到相同答案。"""

import json

import httpx


def responder(request, sent):
    """按调用次数返回文字，不读取订单内容。
    缺失历史时仍能返回看似正确的答案。"""
    body = json.loads(request.content)
    sent.append(body["messages"])
    text = "订单 A7" if len(sent) == 1 else "准备查询 A7"
    msg = {"role": "assistant", "content": text}
    return httpx.Response(200, json={"choices": [{"message": msg}]})


def ask(client, messages, model="demo"):
    """检查 HTTP 状态和返回消息结构，把客户端发出的消息与模型回复分开保留。"""
    result = client.post("/chat/completions", json={"model": model, "messages": messages})
    result.raise_for_status()
    return result.json()["choices"][0]["message"]


def replay():
    """每次实验使用独立记录，导入模块不会触发请求。"""
    sent = []
    history = [{"role": "system", "content": "只引用已提供的订单信息"}]
    with httpx.Client(
        transport=httpx.MockTransport(lambda req: responder(req, sent)),
        base_url="https://example.invalid",
        timeout=5,
    ) as client:
        history.append({"role": "user", "content": "我的订单编号是 A7"})
        history.append(ask(client, history))
        history.append({"role": "user", "content": "查一下它"})
        reply = ask(client, history)
        incomplete = ask(client, [history[0], history[-1]])
    assert sent[1] == history
    assert sent[1][-2] == {"role": "assistant", "content": "订单 A7"}
    assert reply["content"] == "准备查询 A7"
    assert reply == incomplete
    assert all("A7" not in msg["content"] for msg in sent[2])
    return sent, reply, incomplete


if __name__ == "__main__":
    sent, reply, incomplete = replay()
    print("各次发送消息数", [len(row) for row in sent])
    print("回复相等", reply == incomplete, "请求相等", sent[1] == sent[2])
