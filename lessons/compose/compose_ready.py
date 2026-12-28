from graphlib import CycleError, TopologicalSorter

deps = {"postgres": set(), "redis": set(),
        "api": {"postgres", "redis"}, "adminer": {"postgres"}}

def ready(graph, healthy):
    order = TopologicalSorter(graph).static_order()
    available = set()
    for name in order:
        if name in healthy and graph[name] <= available:
            available.add(name)
    return available

running = set(deps)
assert not ready(deps, set())
without_cache = ready(deps, running - {"redis"})
assert "adminer" in without_cache and "api" not in without_cache
assert ready(deps, running) == running
try:
    ready(dict(deps, postgres={"api"}), running)
except CycleError:
    pass
else:
    raise AssertionError("未识别循环依赖")
print("数据库就绪可开管理页｜缓存也就绪才可开 API")
