routes = {"fast": [("primary", "chat"), ("backup", "chat")]}
config = {"prompt": "v3"}

def serve(alias, protocol, invoke):
    version = config["prompt"]
    candidates = [name for name, p in routes.get(alias, ()) if p == protocol]
    if not candidates:
        raise ValueError("协议不匹配")
    trace = []
    for name in candidates:
        status, used = invoke(name, version)
        trace.append((name, version, used))
        if status == "ok":
            return trace
        if status != "timeout":
            break
    raise RuntimeError(trace)

calls = []
def provider(name, version):
    calls.append((name, version))
    config["prompt"] = "v4"
    return ("timeout", 5) if name == "primary" else ("ok", 10)


trace = serve("fast", "chat", provider)
assert trace == [("primary", "v3", 5), ("backup", "v3", 10)]
assert sum(row[2] for row in trace) == 15
next_trace = serve("fast", "chat", provider)
assert next_trace == [("primary", "v4", 5), ("backup", "v4", 10)]
assert calls == [("primary", "v3"), ("backup", "v3"), ("primary", "v4"), ("backup", "v4")]
try:
    serve("fast", "responses", provider)
except ValueError:
    assert len(calls) == 4
else:
    raise AssertionError("不兼容的协议被放行")
print(f"{trace[0][1]} → {trace[-1][0]}，累计用量 {sum(row[2] for row in trace)}")
