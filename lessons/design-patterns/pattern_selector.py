def choose(state):
    if state.get("missing"):
        return "Tool Use"
    if state.get("new_fact"):
        return "ReAct"
    if state.get("draft"):
        return "Reflection"
    if state.get("depends_on"):
        return "Planning"
    if state.get("independent", 0) >= 2:
        return "Multi-Agent"
    return "澄清"

cases = [({"missing": "订单明细"}, "Tool Use"),
         ({"new_fact": "已取消"}, "ReAct"), ({"draft": "排查报告"}, "Reflection"),
         ({"depends_on": ["先读数据再合并"]}, "Planning"),
         ({"independent": 2}, "Multi-Agent")]
assert all(choose(state) == expected for state, expected in cases)
assert choose({}) == "澄清"
trace = [choose(state) for state, _ in cases[:3]]
print(" → ".join(trace) + "｜五种模式已覆盖")
