def answer(rows, question, revision):
    kind = {"应该多久": "制度", "代码写多久": "源码", "实际多久": "运行"}[question]
    values = {minutes for source, rev, minutes in rows
              if source == kind and rev == revision}
    return next(iter(values)) if len(values) == 1 else "待核实"

rows = [("制度", "r2", 60), ("源码", "r2", 30), ("运行", "r1", 60)]
assert answer(rows, "应该多久", "r2") == 60
assert answer(rows, "代码写多久", "r2") == 30
assert answer(rows, "实际多久", "r2") == "待核实"
rows.append(("运行", "r2", 30))
assert answer(rows, "实际多久", "r2") == 30
print("制度 60 分钟｜源码 30 分钟｜现场先待核实")
