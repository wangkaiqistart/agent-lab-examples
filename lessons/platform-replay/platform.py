log, receipts = [], {}

def submit(team, project, run, question, remaining, *, backup_ok=True):
    if team != "dev" or project not in ("alpha", "beta"):
        return {"status": "denied"}
    if (not all(isinstance(s, str) and s.strip() for s in (run, question))
            or type(backup_ok) is not bool):
        return {"status": "invalid"}
    key = (team, project, run)
    if key in receipts:
        original, saved = receipts[key]
        if question != original:
            return {"status": "conflict"}
        return saved.copy()
    if type(remaining) is not int or remaining < 7:
        return {"status": "blocked"}

    log.append((key, "retrieve", 0))
    log.append((key, "primary", 2))
    log.append((key, "backup", 5))
    result = {"status": "ok" if backup_ok else "failed", "run": run}
    if backup_ok:
        result["ref"] = "release@v3"
    # 只存字符串字段，交给调用者时复制一次。
    receipts[key] = (question, result)
    return result.copy()

def fee(key):
    return sum(cost for owner, _, cost in log if owner == key)

first = ("dev", "alpha", "r1")
response = submit(*first, "发布规范", 7)
assert response["status"] == "ok" and response["ref"] == "release@v3"
response["ref"] = "other"
saved = submit(*first, "发布规范", None)
assert saved["ref"] == "release@v3"
saved.clear()
assert submit(*first, "发布规范", 7) == {"status": "ok", "run": "r1", "ref": "release@v3"}
assert submit(*first, "换个问题", 7)["status"] == "conflict"
assert [step for _, step, _ in log] == ["retrieve", "primary", "backup"]
assert [cost for _, _, cost in log] == [0, 2, 5] and fee(first) == 7

before = len(log)
for team, project in [("ops", "alpha"), ("dev", "unknown")]:
    assert submit(team, project, "r1", "发布规范", 7)["status"] == "denied"
denied_calls = len(log) - before
for run in ("", " ", 1, True, None, []):
    assert submit("dev", "alpha", run, "发布规范", 7)["status"] == "invalid"
for flag in ("failed", 1, 0, None):
    assert submit("dev", "alpha", "r2", "发布规范", 7, backup_ok=flag)["status"] == "invalid"
for task in ("  ", [], None):
    assert submit("dev", "alpha", "r2", task, 7)["status"] == "invalid"
assert set(receipts) == {first} and len(log) == before
assert denied_calls == 0
for amount in (None, 0, 6, True, 7.0):
    assert submit("dev", "alpha", "r2", "发布规范", amount)["status"] == "blocked"
assert len(log) == before

second = ("dev", "beta", "r1")
failed = submit(*second, "发布规范", 7, backup_ok=False)
assert failed["status"] == "failed" and "ref" not in failed
assert submit(*second, "发布规范", 7) == failed
assert fee(second) == 7 and len(log) == 6
print(f"一次成功共计 {fee(first)} 分，越权请求调用 {denied_calls} 次")
