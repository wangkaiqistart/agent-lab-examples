registry, undo, log = {}, [], []

def unload():
    failed, errors = [], []
    while undo:
        cleanup = undo.pop()
        try:
            cleanup()
        except Exception as exc:
            errors.append(type(exc).__name__)
            failed.append(cleanup)
    # failed 按执行顺序收集，恢复原登记顺序后，下次仍从末尾取。
    undo.extend(reversed(failed))
    return errors


def close():
    log.append("监听器")
    if log.count("监听器") == 1:
        raise RuntimeError("稍后重试")


def load(services):
    if "tools" not in services or undo:
        return False

    def remove():
        registry.pop("get_order")
        log.append("工具")

    registry["get_order"] = lambda: "A"
    undo.extend([remove, close])
    return True


assert not load(set()) and load({"tools"})
assert registry["get_order"]() == "A"
assert unload() == ["RuntimeError"]
assert not registry and undo == [close]
assert not load({"tools"})
assert unload() == [] and not undo
assert unload() == []
assert log == ["监听器", "工具", "监听器"]

# 独立测试两个清理都失败。B 已完成，第二轮不要再执行。
calls = []


def action(name, error=None):
    def cleanup():
        calls.append(name)
        if error and calls.count(name) == 1:
            raise error(name)
    return cleanup


undo.extend([action("A", OSError), action("B"), action("C", RuntimeError)])
assert unload() == ["RuntimeError", "OSError"]
assert calls == ["C", "B", "A"] and len(undo) == 2
assert unload() == [] and not undo
assert unload() == [] and calls == ["C", "B", "A", "C", "A"]
print("监听器尝试 2 次，工具撤销 1 次")
