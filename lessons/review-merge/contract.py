rules = {"隔离", "明细", "查询次数"}
files = {"test_orders.py": ["test_owner", "test_items", "test_count"]}
assigned = dict(task="coverage", worker="reviewer", run_id="R1", version="v2")

def check(result, log):
    # 读写事件已由宿主按一次分派和快照归档，报告无法替换日志。
    if any(not isinstance(row, dict) or row.get("status") != "done"
           for row in (result, log)):
        return False
    for key, expected in assigned.items():
        if not expected.strip() or result.get(key) != expected or log.get(key) != expected:
            return False
    reads = log.get("reads")
    if log.get("writes") != [] or not isinstance(reads, list):
        return False
    if any(not isinstance(p, str) or p not in files for p in reads):
        return False
    facts = result.get("facts")
    if not isinstance(facts, dict) or set(facts) != rules:
        return False
    for ref in facts.values():
        if not isinstance(ref, (tuple, list)) or len(ref) != 3:
            return False
        path, line, quote = ref
        if path not in reads or type(line) is not int or not 1 <= line <= len(files[path]):
            return False
        if files[path][line - 1] != quote:
            return False
    return True

path = "test_orders.py"
facts = {key: (path, n, files[path][n - 1])
         for n, key in enumerate(["隔离", "明细", "查询次数"], 1)}
log = dict(assigned, status="done", reads=[path], writes=[])
good = dict(assigned, status="done", facts=facts)
bad = [(dict(good, facts={}), log), (dict(good, status="partial"), log)]
for ref in [(path, 2, "test_owner"), (path, True, "test_owner"), (path, 1, "凭空引用")]:
    bad.append((dict(good, facts=dict(facts, 隔离=ref)), log))
for patch in [dict(version="v1"), dict(writes=["app/orders.py"]), dict(reads=[]),
              dict(worker="other"), dict(status="timeout"), dict(run_id="R2"),
              dict(status="cancelled"), dict(reads=[path, "other.py"])]:
    bad.append((good, log | patch))
for patch in [dict(version=""), dict(task="other"), dict(run_id="R2")]:
    bad.append((good | patch, log | patch))
accepted = check(good, log)
assert accepted
verdicts = [check(report, events) for report, events in bad]
assert not any(verdicts)
print(f"{len(bad)} 份退回，1 份进入人工复核")
