import ast
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

test = TestCase()

def verify(source):
    # 检查固定函数的一条比较表达式，不加载或执行仓库模块。
    # 只接收固定签名和单行返回。额外函数、装饰器、前置语句都不能被忽略。
    for op, compare in (("<", int.__lt__), ("<=", int.__le__)):
        expected = f"def valid(today, end): return today {op} end"
        if ast.dump(ast.parse(source)) == ast.dump(ast.parse(expected)):
            break
    else:
        raise ValueError("样本超出了支持的比较表达式")
    return [compare(day, 10) == truth for day, truth in [(9, True), (10, True), (11, False)]]

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "policy.py").write_text("def valid(today, end):\n    return today < end\n")
    (root / "rules.md").write_text("到期当日仍有效")
    before = {f.name: f.read_text() for f in root.iterdir()}
    targets = [p for p, text in before.items() if p.endswith(".py") and "def valid(" in text]
    test.assertEqual(targets, ["policy.py"])
    test.assertEqual(before["rules.md"], "到期当日仍有效")
    path = root / targets[0]
    source = path.read_text()
    test.assertEqual(verify(source), [True, False, True])
    test.assertEqual(source.count("today < end"), 1)
    for unexpected in (source + "x = 1", source + source):
        try:
            verify(unexpected)
        except ValueError:
            continue
        raise AssertionError("含额外语句的样本被误判为通过")
    path.write_text(source.replace("today < end", "today <= end", 1))
    after = {f.name: f.read_text() for f in root.iterdir()}
    test.assertEqual(after.keys(), before.keys())
    test.assertEqual([f for f in after if before[f] != after[f]], targets)
    test.assertTrue(all(verify(path.read_text())))
print("旧版边界失败｜只改 policy.py｜新版三项通过")
