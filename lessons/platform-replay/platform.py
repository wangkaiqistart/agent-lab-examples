log, receipts = [], {}

def submit(team, run):
    key = (team, run)
    if team != "dev":
        return {"status": "denied"}
    if key in receipts:
        return receipts[key]
    log.append((key, "retrieve", 0))
    ref = "release@v3"
    for model, ok, cost in [("primary", False, 2), ("backup", True, 5)]:
        log.append((key, model, cost))
        if ok:
            receipts[key] = {"status": "ok", "ref": ref, "run": run}
            return receipts[key]
    return {"status": "failed"}

receipt = submit("dev", "r1")
assert receipt["ref"] == "release@v3"
assert submit("dev", "r1") == receipt
assert submit("other", "r1") == {"status": "denied"}
assert [step for _, step, _ in log] == ["retrieve", "primary", "backup"]
assert all(key == ("dev", "r1") for key, _, _ in log)
assert sum(cost for _, _, cost in log) == 7
print("一次成功共计 7 分，越权请求调用 0 次")
