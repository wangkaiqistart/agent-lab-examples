from copy import deepcopy
from unittest import TestCase

test = TestCase()

registry = {}

def tool(name):
    def register(func):
        if name in registry:
            raise ValueError("duplicate tool")
        registry[name] = func
        return func
    return register

@tool("questions")
def questions(history):
    """返回所有非空用户问题。"""
    return [m["content"].strip() for m in history
            if m.get("role") == "user" and isinstance(m.get("content"), str)
            and m["content"].strip()]

@tool("count")
def count(history):
    """统计非空用户问题。"""
    return len(questions(history))

catalog = {name: fn.__doc__ for name, fn in registry.items()}
history = [{"role": "user", "content": " 到哪了？ "},
           {"role": "assistant", "content": "在途"},
           {"role": "user", "content": "  "}]
original = deepcopy(history)
try:
    tool("count")(questions)
except ValueError:
    pass
else:
    raise AssertionError("重名工具应被拒绝")
test.assertIs(registry["count"], count)
test.assertEqual(registry["questions"](history), ["到哪了？"])
test.assertEqual(catalog, {"questions": "返回所有非空用户问题。", "count": "统计非空用户问题。"})
test.assertEqual(registry["count"]([]), 0)
test.assertEqual(registry["count"](history), 1)
def last(history):
    return next(reversed(questions(history)), None)

test.assertEqual(last(history), "到哪了？")
test.assertIsNone(last([]))
extended = history + [{"role": "user", "content": " 几点到？ "}]
test.assertEqual(registry["questions"](extended), ["到哪了？", "几点到？"])
test.assertEqual(registry["count"](extended), 2)
damaged = extended + [{"role": "user"}, {"role": "user", "content": None},
                      {"role": "user", "content": 42}]
test.assertEqual(registry["questions"](damaged), ["到哪了？", "几点到？"])
test.assertEqual(last(damaged), "几点到？")
test.assertEqual(count(damaged), 2)
test.assertEqual(registry["questions"]([{"role": "system", "content": "规则"}]), [])
test.assertEqual(history, original)
print(f"已注册 {len(catalog)} 项｜有效提问 {registry['count'](history)} 条")
