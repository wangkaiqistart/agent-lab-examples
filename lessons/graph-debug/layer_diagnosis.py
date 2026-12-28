import json
from unittest import TestCase

test = TestCase()

def inspect(run):
    problems = []
    if not run["format_instruction"].strip():
        problems.append("Prompt")
    if "当前政策" not in run["evidence"]:
        problems.append("Context")
    try:
        valid = type(json.loads(run["output"])) is dict
    except (TypeError, ValueError):
        valid = False
    if not run["enabled"] <= run["authorized"] or (run["format_instruction"] == "JSON" and not valid):
        problems.append("Harness")
    if len(run["calls"]) >= 3 and len(set(run["calls"][-3:])) == 1:
        problems.append("Loop")
    if ("待审批", "批准") not in run["edges"]:
        problems.append("Graph")
    return problems

base = dict(format_instruction="JSON", output='{"status":"draft"}', evidence=["当前政策"], enabled={"查单"},
            authorized={"查单"}, calls=["查单"], edges=[("待审批", "批准")])
cases = [dict(format_instruction=""), dict(evidence=[]), dict(enabled={"退款"}),
         dict(calls=["search"] * 3), dict(edges=[])]
test.assertFalse(inspect(base))
test.assertEqual(inspect(base | {"output": "没问题"}), ["Harness"])
test.assertTrue(all(len(inspect(base | patch)) == 1 for patch in cases))
test.assertEqual([inspect(base | patch)[0] for patch in cases], [
    "Prompt", "Context", "Harness", "Loop", "Graph"])
both = inspect(base | cases[1] | cases[3])
test.assertEqual(both, ["Context", "Loop"])
test.assertEqual(len(inspect(base | {key: value for patch in cases for key, value in patch.items()})), 5)
print("五层各命中一次｜组合故障 " + "、".join(both))
