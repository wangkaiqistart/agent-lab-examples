from unittest import TestCase

test = TestCase()

experts = {"审查": ["检查", "代码"], "测试": ["用例", "测试"],
           "文档": ["整理", "笔记"], "计算": ["求和", "均值"]}

def route(task, k=2):
    if type(k) is not int or not 1 <= k <= len(experts):
        raise ValueError("k 超出范围")
    score = {name: sum(w in task for w in words) for name, words in experts.items()}
    ranked = sorted(score, key=lambda n: (-score[n], n))
    return [name for name in ranked if score[name] > 0][:k]

for invalid in [-1, 0, 5, True, 1.5]:
    try:
        route("检查代码", invalid)
    except ValueError:
        continue
    raise AssertionError("非法 k 未被拒绝")
selected = route("检查代码和用例")
shared, size = 20, 20
total = shared + len(experts) * size
active = shared + len(selected) * size
test.assertEqual(selected, ["审查", "测试"])
test.assertEqual(route("你好"), [])
test.assertEqual(len(route("检查 代码 测试 整理 求和")), 2)
print(f"{'、'.join(selected)}｜总量 {total}｜激活 {active}")
