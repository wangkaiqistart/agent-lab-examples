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

def provider(name, version):
    config["prompt"] = "v4"  # 下一次请求才能用新版
    return ("timeout", 5) if name == "primary" else ("ok", 10)

trace = serve("fast", "chat", provider)
assert trace == [("primary", "v3", 5), ("backup", "v3", 10)]
assert sum(row[2] for row in trace) == 15
try:
    serve("fast", "responses", provider)
except ValueError:
    print("v3 → backup，累计用量 15")
else:
    raise AssertionError("不兼容的协议被放行")
