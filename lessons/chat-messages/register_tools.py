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
            if m.get("role") == "user" and m.get("content", "").strip()]

@tool("count")
def count(history):
    """统计非空用户问题。"""
    return len(questions(history))

catalog = {name: fn.__doc__ for name, fn in registry.items()}
history = [{"role": "user", "content": " 到哪了？ "},
           {"role": "assistant", "content": "在途"},
           {"role": "user", "content": "  "}]
try:
    tool("count")(questions)
except ValueError:
    pass
else:
    raise AssertionError("重名工具应被拒绝")
assert registry["count"] is count
assert registry["questions"](history) == ["到哪了？"]
assert history[0]["content"].startswith(" ")
print(f"已注册 {len(catalog)} 项｜有效提问 {registry['count'](history)} 条")
