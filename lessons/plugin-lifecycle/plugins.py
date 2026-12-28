from unittest import TestCase

test = TestCase()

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


test.assertFalse(load(set()))
test.assertTrue(load({"tools"}))
test.assertEqual(registry["get_order"](), "A")
test.assertEqual(unload(), ["RuntimeError"])
test.assertFalse(registry)
test.assertEqual(undo, [close])
test.assertFalse(load({"tools"}))
test.assertEqual(unload(), [])
test.assertFalse(undo)
test.assertEqual(unload(), [])
test.assertEqual(log, ["监听器", "工具", "监听器"])

# 独立测试两个清理都失败。B 已完成，第二轮不要再执行。
calls = []


def action(name, error=None):
    def cleanup():
        calls.append(name)
        if error and calls.count(name) == 1:
            raise error(name)
    return cleanup


undo.extend([action("A", OSError), action("B"), action("C", RuntimeError)])
test.assertEqual(unload(), ["RuntimeError", "OSError"])
test.assertEqual(calls, ["C", "B", "A"])
test.assertEqual(len(undo), 2)
test.assertEqual(unload(), [])
test.assertFalse(undo)
test.assertEqual(unload(), [])
test.assertEqual(calls, ["C", "B", "A", "C", "A"])
print("监听器尝试 2 次，工具撤销 1 次")
