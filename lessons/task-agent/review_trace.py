repo = {"order.py": "def fee(n): return n * 3", "note.md": "计费规则"}
diff = {"order.py": "单价 2 调整为 3"}
version = "v2"
reports = {("order.py", "v1"): "通过"}
tools = {"list": lambda: sorted(repo), "diff": lambda: diff.copy(),
         "read": lambda path: repo[path], "test": lambda path, revision: reports.get((path, revision))}
trace = []

def invoke(name, *args):
    if name not in tools:
        raise PermissionError(name)
    result = tools[name](*args)
    trace.append((name, args, result))
    return result

files = invoke("list")
for path in invoke("diff"):
    assert path in files
    source = invoke("read", path)
    result = invoke("test", path, version)
    assert result is None and "3" in source
try:
    invoke("write", "order.py", "")
except PermissionError:
    assert len(trace) == 4 and repo["order.py"] == source
else:
    raise AssertionError("越权写入")
print("读取 4 项证据｜缺少测试记录｜写入被拒绝")
reports["order.py", "v2"] = "失败"
latest = invoke("test", "order.py", version)
assert latest == "失败"
