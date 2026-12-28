from dataclasses import dataclass
from datetime import date
from unittest import TestCase

test = TestCase()

client = ("华东", "零售", "标准")

@dataclass(frozen=True)
class Policy:
    version: int
    start: date
    end: date
    scope: tuple

frozen = (Policy(1, date(2024, 1, 1), date(2025, 1, 1), client),
          Policy(2, date(2025, 1, 1), date(2026, 1, 1), client))

def replay(candidates, day, scope, *, legacy=False):
    trace = [("检索", candidates)]
    ranked = candidates if legacy else tuple(
        p for p in candidates if p.start <= day < p.end and p.scope == scope
    )
    top = ranked[:1]
    # 只记录送入与引用的政策，未连接真实模型。
    return trace + [("重排", top), ("装配", top), ("生成", top)]

def lost(trace, version):
    return next((step for step, rows in trace
                 if all(row.version != version for row in rows)), None)

def run(day, scope=client, *, sink=None, **options):
    trace = replay(frozen, day, scope, **options)
    if sink is not None:
        sink(trace[-1])
    return trace

notices = []
day = date(2025, 1, 1)
old = run(day, legacy=True)
new = run(day)
stage = lost(old, 2)
test.assertEqual(old[0], new[0])
test.assertEqual(stage, "重排")
test.assertIsNone(lost(new, 2))
test.assertEqual(new[-1][1], (frozen[1],))
test.assertEqual(run(date(2024, 12, 31))[-1][1], (frozen[0],))
test.assertFalse(run(date(2026, 1, 1))[-1][1])
test.assertFalse(run(day, ("华北", "零售", "标准"))[-1][1])
test.assertFalse(replay((), day, client)[-1][1])
test.assertFalse(notices)
count = len(notices)
run(day, sink=notices.append)
test.assertEqual(len(notices), 1)
print(f"首次丢失在{stage}，回放引用 v{new[-1][1][0].version}，通知 {count} 次")
