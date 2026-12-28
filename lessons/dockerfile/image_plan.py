import shlex

def command(image, listen, container_port, host_port):
    if any(type(p) is not int or not 1 <= p <= 65535 for p in (listen, container_port, host_port)):
        raise ValueError("port")
    if listen != container_port:
        raise ValueError("端口不一致")
    return ["docker", "run", "--rm", "-p", f"127.0.0.1:{host_port}:{container_port}",
            "--mount", "type=volume,src=rules,dst=/rules,readonly",
            "--mount", "type=volume,src=state,dst=/data", "--env", "MODEL_API_KEY", image]

args = command("agent-demo:1.0", 8000, 8000, 8080)
assert "127.0.0.1:8080:8000" in args
assert args.count("--mount") == 2
assert "type=volume,src=rules,dst=/rules,readonly" in args
assert "type=volume,src=state,dst=/data" in args
assert not any(x.startswith("MODEL_API_KEY=") for x in args)
for bad in [(8000, 9000, 8080), (8000, 8000, 0), (8000, 8000, 1.2), (True, 1, 80)]:
    try:
        command("agent-demo:1.0", *bad)
    except ValueError:
        continue
    raise AssertionError("错误映射被放行")
print(shlex.join(args))
print("8080 → 8000｜输入只读｜数据独立保存")
