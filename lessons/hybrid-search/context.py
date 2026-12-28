from unittest import TestCase

test = TestCase()

memory = {"login": "python -m unittest", "billing": "python -m unittest fees"}
docs = {("login", "v1"): "到期仍有效", ("login", "v2"): "到期即无效",
        ("billing", "v2"): "账单按月结算"}

def prepare(repo, version, allowed, limit):
    key = f"policy@{version}"
    if not {(repo, "test-guide"), (repo, key)} <= allowed:
        return None
    if repo not in memory or (repo, version) not in docs:
        return None
    text = f"{memory[repo]} [{repo}/test-guide] | {docs[repo, version]} [{repo}/{key}]"
    return text if len(text) <= limit else None

allowed = {("login", item) for item in ("test-guide", "policy@v1", "policy@v2")}
first = prepare("login", "v1", allowed, 100)
second = prepare("login", "v2", allowed, 100)
test.assertIn("python -m unittest", first)
test.assertIn("python -m unittest", second)
test.assertIn("仍有效", first)
test.assertIn("即无效", second)
test.assertNotIn("v1", second)
test.assertIsNone(prepare("login", "v2", {("login", "test-guide")}, 100))
test.assertIsNone(prepare("login", "v3", allowed | {("login", "policy@v3")}, 100))
test.assertIsNone(prepare("login", "v2", allowed, 10))
test.assertIsNone(prepare("billing", "v2", allowed, 100))
billing = {("billing", "test-guide"), ("billing", "policy@v2")}

test.assertEqual(prepare("login", "v2", allowed, len(second)), second)
test.assertIsNone(prepare("login", "v2", allowed, len(second) - 1))
print(first)
print(second)

test.assertIn("按月结算", prepare("billing", "v2", billing, 100))
print("测试命令可复用，第二次只引用 policy@v2")
