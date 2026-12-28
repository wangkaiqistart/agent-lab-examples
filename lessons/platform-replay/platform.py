from unittest import TestCase

test = TestCase()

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
test.assertEqual(response["status"], "ok")
test.assertEqual(response["ref"], "release@v3")
response["ref"] = "other"
saved = submit(*first, "发布规范", None)
test.assertEqual(saved["ref"], "release@v3")
saved.clear()
test.assertEqual(submit(*first, "发布规范", 7), {"status": "ok", "run": "r1", "ref": "release@v3"})
test.assertEqual(submit(*first, "换个问题", 7)["status"], "conflict")
test.assertEqual([step for _, step, _ in log], ["retrieve", "primary", "backup"])
test.assertEqual([cost for _, _, cost in log], [0, 2, 5])
test.assertEqual(fee(first), 7)

before = len(log)
for team, project in [("ops", "alpha"), ("dev", "unknown")]:
    test.assertEqual(submit(team, project, "r1", "发布规范", 7)["status"], "denied")
denied_calls = len(log) - before
for run in ("", " ", 1, True, None, []):
    test.assertEqual(submit("dev", "alpha", run, "发布规范", 7)["status"], "invalid")
for flag in ("failed", 1, 0, None):
    test.assertEqual(submit("dev", "alpha", "r2", "发布规范", 7, backup_ok=flag)["status"], "invalid")
for task in ("  ", [], None):
    test.assertEqual(submit("dev", "alpha", "r2", task, 7)["status"], "invalid")
test.assertEqual(set(receipts), {first})
test.assertEqual(len(log), before)
test.assertEqual(denied_calls, 0)
for amount in (None, 0, 6, True, 7.0):
    test.assertEqual(submit("dev", "alpha", "r2", "发布规范", amount)["status"], "blocked")
test.assertEqual(len(log), before)

second = ("dev", "beta", "r1")
failed = submit(*second, "发布规范", 7, backup_ok=False)
test.assertEqual(failed["status"], "failed")
test.assertNotIn("ref", failed)
test.assertEqual(submit(*second, "发布规范", 7), failed)
test.assertEqual(fee(second), 7)
test.assertEqual(len(log), 6)
print(f"一次成功共计 {fee(first)} 分，越权请求调用 {denied_calls} 次")
