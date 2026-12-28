from datetime import date, timedelta
import json
from unittest import TestCase

test = TestCase()

rows = [("demo", 1), ("demo", 8), ("demo", 14), ("demo", 15), ("other", 8)]
end = date(2026, 3, 15)
start = end - timedelta(days=7)
context = [{"role": "system", "content": "只按查询记录统计完整自然日。"},
           {"role": "user", "content": "demo 最近一周新增 Issue 变多了吗？"}]

def count(repo, left, right):
    return sum(r == repo and left <= date(2026, 3, d) < right for r, d in rows)

context.append({"role": "assistant", "call": "issues", "id": "c1"})
report = {"previous": count("demo", start - timedelta(days=7), start),
          "latest": count("demo", start, end)}
context.append({"role": "tool", "tool_call_id": "c1", "content": json.dumps(report)})
test.assertEqual(context[-1]["tool_call_id"], context[-2]["id"])
result = json.loads(context[-1]["content"])
test.assertEqual(result, {"previous": 1, "latest": 2})


def trend(previous, latest):
    if latest == previous:
        return "持平"
    return "上升" if latest > previous else "下降"


test.assertEqual(trend(2, 2), "持平")
test.assertEqual(trend(3, 2), "下降")
change = trend(result["previous"], result["latest"])
print(f"前七天 {result['previous']}｜近七天 {result['latest']}｜新增数量{change}")
