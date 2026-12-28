from dataclasses import dataclass

@dataclass(frozen=True)
class Memory:
    project: str
    source: str
    snapshot: str
    expires: int
    claim: str

def recall(item, project, files, now):
    if item.project != project:
        return "不可见"
    if now >= item.expires or files.get(item.source) != item.snapshot:
        return "重新核对"
    return item.claim

policy = "now < expires"
item = Memory("login", "auth.py", policy, 10, "到期时拒绝访问")
repo = {"auth.py": policy}
assert recall(item, "login", repo, 9) == item.claim
assert recall(item, "payments", repo, 9) == "不可见"
assert recall(item, "login", repo, 10) == "重新核对"
for files in ({}, {"auth.py": "now <= expires"}):
    assert recall(item, "login", files, 5) == "重新核对"
print("只复用同项目且来源有效的记忆")
