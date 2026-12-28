text = "付款后订单还没更新"
rule = "分类" if "付款" in text else "转人工"
expert = "先核实" if "付款" in text and "没更新" in text else "补充信息"
prediction = {"intent": "付款异常", "score": 0.91}
action = {"name": "查单", "id": "A17"}
calls = []

def execute(user, proposal):
    if proposal["name"] != "查单" or proposal["id"] not in {"u1": {"A17"}}.get(user, set()):
        return "拒绝"
    calls.append(proposal["id"])
    return {"A17": "待同步"}[proposal["id"]]

wrong_user = execute("u2", action)
assert wrong_user == "拒绝" and not calls
wrong_action = execute("u1", dict(action, name="改址"))
assert wrong_action == "拒绝" and not calls
answer = execute("u1", action)
assert calls == ["A17"]
print(f"规则 {rule}｜专家 {expert}｜模型 {prediction['intent']}｜动作 {action['name']}｜结果 {answer}")
