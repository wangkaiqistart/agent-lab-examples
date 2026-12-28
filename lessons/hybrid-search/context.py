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
assert "python -m unittest" in first and "python -m unittest" in second
assert "仍有效" in first and "即无效" in second and "v1" not in second
assert prepare("login", "v2", {("login", "test-guide")}, 100) is None
assert prepare("login", "v3", allowed | {("login", "policy@v3")}, 100) is None
assert prepare("login", "v2", allowed, 10) is None
assert prepare("billing", "v2", allowed, 100) is None
billing = {("billing", "test-guide"), ("billing", "policy@v2")}

assert prepare("login", "v2", allowed, len(second)) == second
assert prepare("login", "v2", allowed, len(second) - 1) is None
print(first)
print(second)

assert "按月结算" in prepare("billing", "v2", billing, 100)
print("测试命令可复用，第二次只引用 policy@v2")
