from dataclasses import dataclass

@dataclass(frozen=True)
class Policy:
    version: int
    text: str

frozen = (Policy(1, "旧规则"), Policy(2, "现行规则"))
def replay(candidates, rank, sink=None):
    trace = [("检索", candidates)]
    top = tuple(rank(candidates)[:1])
    trace += [("重排", top), ("装配", top), ("生成", top)]
    if sink is not None:
        sink(top)
    return trace

def lost(trace, version):
    return next((step for step, rows in trace
                 if all(row.version != version for row in rows)), None)

notices = []
old = replay(frozen, lambda rows: rows)
new = replay(frozen, lambda rows: sorted(rows, key=lambda x: -x.version))
assert old[0] == new[0] and lost(old, 2) == "重排"
assert lost(new, 2) is None and new[-1][1][0].version == 2
assert not notices
replay(frozen, lambda rows: rows, notices.append)
assert len(notices) == 1
print("首次丢失在重排，回放引用 v2，通知 0 次")
