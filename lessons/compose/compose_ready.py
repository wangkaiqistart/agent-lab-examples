from graphlib import CycleError, TopologicalSorter

deps = {"db": set(), "redis": set(), "api": {"db", "redis"}, "adminer": {"db"}}

def ready(graph, healthy):
    if any(required - graph.keys() for required in graph.values()):
        raise ValueError("未知依赖")
    result = set()
    for name in TopologicalSorter(graph).static_order():
        if name in healthy and graph[name] <= result:
            result.add(name)
    return result

running = set(deps)
assert ready(deps, set()) == set()
assert ready(deps, running) == running
assert ready(deps, running - {"db"}) == {"redis"}
assert ready(deps, running - {"api"}) == {"db", "redis", "adminer"}
without_cache = running - {"redis"}
assert ready(deps, without_cache) == {"db", "adminer"}
optional = dict(deps, api={"db"})
assert ready(optional, without_cache) == {"db", "api", "adminer"}
assert "redis" in deps["api"]
for graph, error in [(dict(deps, db={"api"}), CycleError), (dict(deps, api={"missing"}), ValueError)]:
    try:
        ready(graph, running)
    except error as exc:
        assert type(exc) is error
    else:
        raise AssertionError("无效依赖被放行")
print("数据库就绪可开管理页｜强依赖缓存时 API 继续等")
