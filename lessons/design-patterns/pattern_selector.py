from unittest import TestCase

test = TestCase()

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
test.assertTrue(all(choose(state) == expected for state, expected in cases))
test.assertEqual(choose({}), "澄清")
test.assertEqual(choose({"missing": "附件", "draft": "初稿"}), "Tool Use")
test.assertEqual(choose({"missing": "接口记录", "draft": "初稿", "depends_on": ["核对版本"]}), "Tool Use")
trace = [choose(state) for state, _ in cases[:3]]
print(" → ".join(trace) + "｜五种模式已覆盖")
