rules = {"隔离", "明细", "查询次数"}
files = {"test_orders.py": ["test_owner", "test_items", "test_count"]}

def check(result, log):
    # log 来自父任务的执行记录，不能交给子任务自行填写。
    if log.get("status") != "done" or result.get("status") != "done":
        return False
    if log.get("writes") != [] or not isinstance(log.get("reads"), list):
        return False
    for key in ("worker", "run_id", "version"):
        if not log.get(key) or result.get(key) != log[key]:
            return False
    facts = result.get("facts")
    if not isinstance(facts, dict) or set(facts) != rules:
        return False
    if not set(log["reads"]).issubset(files):
        return False
    for ref in facts.values():
        if not isinstance(ref, (tuple, list)) or len(ref) != 3:
            return False
        path, line, quote = ref
        if path not in log["reads"]:
            return False
        lines = files.get(path, [])
        if type(line) is not int or not 1 <= line <= len(lines):
            return False
        if lines[line - 1] != quote:
            return False
    return True

facts = {key: ("test_orders.py", n, files["test_orders.py"][n-1])
         for n, key in enumerate(["隔离", "明细", "查询次数"], 1)}
log = dict(worker="reviewer", run_id="R1", version="v2", status="done",
           reads=["test_orders.py"], writes=[])
good = dict(worker="reviewer", run_id="R1", status="done", version="v2", facts=facts)
assert check(good, log)
wrong = {**facts, "隔离": ("test_orders.py", 2, "test_owner")}
assert not check(dict(good, facts={}), log)
assert not check(dict(good, facts=wrong), log)
assert not check(dict(good, status="partial"), log)
for update in [dict(version="v1"), dict(writes=["app/orders.py"]), dict(reads=[]),
               dict(worker="other"), dict(status="timeout"), dict(run_id="R2")]:
    assert not check(good, log | update)
print("九份退回，一份进入人工复核")
