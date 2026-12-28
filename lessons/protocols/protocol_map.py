def channel(source, target):
    routes = {("ui", "agent"): "AG-UI", ("agent", "ui"): "AG-UI",
              ("agent", "agent"): "A2A", ("agent", "tool"): "MCP"}
    return routes.get((source, target))

steps = [("ui", "agent"), ("agent", "agent"), ("agent", "tool"), ("agent", "ui")]
records = [dict(task="T1", step=i, protocol=channel(a, b))
           for i, (a, b) in enumerate(steps, 1)]
assert channel("ui", "tool") is None
assert {r["task"] for r in records} == {"T1"}
assert len(set(r["protocol"] for r in records)) == 3
print(" → ".join(r["protocol"] for r in records) + "｜关联任务 T1")
