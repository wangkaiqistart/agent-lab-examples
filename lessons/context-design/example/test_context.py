from context_manager import ContextManager

context = ContextManager("按规则回答", [], {"语言": "中文"})
first = context.build("查运单")
assert first[0]["role"] == "system"
assert "中文" in str(first) and "查运单" in str(first)
for _ in range(3):
    context.record_error()
second = context.build("查运单")
assert "尝试不同的方法" in str(second)
context.record_error()
context.record_success()
assert context.errors == 0
class Budget:
    # 测试只计字符，换成真实分词器时沿用相同接口。
    max_tokens = 2000

    def count(self, messages):
        return sum(len(m["content"]) for m in messages)

budget = Budget()
history = second
for _ in range(4):
    history = context.build("查运单", history, budget=budget)
    assert sum("按规则回答" in m["content"] for m in history) == 1
    assert sum(m["role"] == "user" for m in history) == 1
assert "第 6 轮" in str(history)
other = ContextManager("按规则回答", [])
prior = [{"role": "user", "content": "原问题"}, {"role": "assistant", "content": "旧答案"}]
fresh = other.build("新问题", prior)
assert fresh[-3:] == prior + [{"role": "user", "content": "新问题"}]
budget.max_tokens = 1
try:
    context.build("查运单", history, budget=budget)
except ValueError:
    assert context.round == 6
else:
    raise AssertionError("超限消息不应发送")
assert other.build("原问题", prior, new_request=True)[-1] == prior[0]
for _ in range(3):
    context.record_error()
try:
    context.build("继续", history, budget=budget)
except ValueError:
    assert context.errors == 3 and context.round == 6
else:
    raise AssertionError("超限时不能消费提醒")

class Unavailable(Budget):
    def count(self, messages):
        raise RuntimeError("计数服务暂不可用")

try:
    context.build("继续", history, budget=Unavailable())
except RuntimeError:
    assert context.errors == 3 and context.round == 6
else:
    raise AssertionError("未取得计数时不能放行")
for invalid in (True, -1, 2.5, float("nan")):
    bad_budget = Budget()
    bad_budget.count = lambda _: invalid
    try:
        context.build("继续", history, budget=bad_budget)
    except ValueError:
        assert context.errors == 3 and context.round == 6
    else:
        raise AssertionError("非法计数不应通过")
budget.max_tokens = 2000
retry = context.build("继续", history, budget=budget)
assert "尝试不同的方法" in str(retry) and context.errors == 0
assert context.round == 7
print("首轮注入偏好，连续失败后提示换方法")
