import re
import shlex

def command(image, listen, container_port, host_port, *, rules_dir="/rules", data_dir="/data"):
    if not isinstance(image, str) or not re.fullmatch(r"[^-\s]\S*", image):
        raise ValueError("镜像名")
    ports = (listen, container_port, host_port)
    if any(type(p) is not int or not 1 <= p <= 65535 for p in ports):
        raise ValueError("端口")
    if listen != container_port:
        raise ValueError("端口不一致")
    for path in (rules_dir, data_dir):
        if not isinstance(path, str) or not re.fullmatch(r"/[a-z][a-z0-9_-]*", path):
            raise ValueError("挂载目标")
    if rules_dir == data_dir:
        raise ValueError("两个卷不能共用目标")
    return ["docker", "run", "--rm", "-p", f"127.0.0.1:{host_port}:{container_port}",
            "--mount", f"type=volume,src=rules,dst={rules_dir},readonly",
            "--mount", f"type=volume,src=state,dst={data_dir}", "--env", "MODEL_API_KEY", image]

image = "agent-demo:1.0"
args = command(image, 8000, 8000, 8080)
assert args[:5] == ["docker", "run", "--rm", "-p", "127.0.0.1:8080:8000"]
assert args[-3:] == ["--env", "MODEL_API_KEY", image]
assert args.count("--mount") == 2
assert "type=volume,src=rules,dst=/rules,readonly" in args
assert "type=volume,src=state,dst=/data" in args
changed = command(image, 1, 1, 65535, rules_dir="/policies", data_dir="/records")
assert "127.0.0.1:65535:1" in changed
assert "type=volume,src=rules,dst=/policies,readonly" in changed
assert "type=volume,src=state,dst=/records" in changed
bad = [(image, 8000, 9000, 8765), ("", 1, 1, 80), ("--help", 1, 1, 80), ("x y", 1, 1, 80)]
for value in (0, 65536, 1.2, "1", True):
    for pos in (1, 2, 3):
        case = [image, 1, 1, 1]
        case[pos] = value
        bad.append(case)
for params, options in [(x, {}) for x in bad] + [
    ((image, 1, 1, 80), {"data_dir": p}) for p in ("/rules", "data", "/a/b", "/a,ro")
]:
    try:
        command(*params, **options)
    except ValueError:
        continue
    raise AssertionError("错误参数被放行")
print(shlex.join(args))
print("8080 → 8000｜规则卷只读｜数据卷可写")
