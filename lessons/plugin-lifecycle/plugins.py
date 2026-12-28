registry, undo, log = {}, [], []

def unload():
    failed = []
    while undo:
        cleanup = undo.pop()
        try:
            cleanup()
        except Exception:
            # 单个回调报错时先记下，继续释放其余资源。下次只重试失败项。
            failed.append(cleanup)
    undo.extend(reversed(failed))

def close():
    log.append("监听器")
    if log.count("监听器") == 1:
        raise RuntimeError("稍后重试")

def load(services):
    if "tools" not in services or undo:
        return False
    registry["get_order"] = lambda: "A"
    def remove():
        registry.pop("get_order")
        log.append("工具")
    undo.extend([remove, close])
    return True

assert not load(set()) and load({"tools"})
unload()
assert not registry and len(undo) == 1
unload()
unload()
assert log == ["监听器", "工具", "监听器"]
print("监听器尝试 2 次，工具撤销 1 次")
