from unittest import TestCase

test = TestCase()

def answer(rows, question, revision):
    kind = {"应该多久": "制度", "代码写多久": "源码", "实际多久": "运行"}[question]
    values = {minutes for source, rev, minutes in rows
              if source == kind and rev == revision}
    return next(iter(values)) if len(values) == 1 else "待核实"

rows = [("制度", "r2", 60), ("源码", "r2", 30), ("运行", "r1", 60)]
test.assertEqual(answer(rows, "应该多久", "r2"), 60)
test.assertEqual(answer(rows, "代码写多久", "r2"), 30)
stages = []
for extra in (None, 30, 15):
    if extra is not None:
        rows.append(("运行", "r2", extra))
    result = answer(rows, "实际多久", "r2")
    stages.append(f"{result} 分钟" if isinstance(result, int) else result)
    print(f"新增 r2 观测 {extra}，当前判断 {stages[-1]}")
test.assertEqual(stages, ["待核实", "30 分钟", "待核实"])
print("制度 60 分钟｜源码 30 分钟｜现场", " → ".join(stages))
