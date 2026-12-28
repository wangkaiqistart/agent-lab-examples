from copy import deepcopy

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
assert registry["count"] is count
assert registry["questions"](history) == ["到哪了？"]
assert catalog == {"questions": "返回所有非空用户问题。", "count": "统计非空用户问题。"}
assert registry["count"]([]) == 0 and registry["count"](history) == 1
def last(history):
    return next(reversed(questions(history)), None)

assert last(history) == "到哪了？"
assert last([]) is None
extended = history + [{"role": "user", "content": " 几点到？ "}]
assert registry["questions"](extended) == ["到哪了？", "几点到？"]
assert registry["count"](extended) == 2
damaged = extended + [{"role": "user"}, {"role": "user", "content": None},
                      {"role": "user", "content": 42}]
assert registry["questions"](damaged) == ["到哪了？", "几点到？"]
assert last(damaged) == "几点到？" and count(damaged) == 2
assert registry["questions"]([{"role": "system", "content": "规则"}]) == []
assert history == original
print(f"已注册 {len(catalog)} 项｜有效提问 {registry['count'](history)} 条")
