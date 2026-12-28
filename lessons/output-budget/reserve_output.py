from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from unittest import TestCase

test = TestCase()

def valid_id(key):
    # True、1.0 和整数 1 能命中字典里的同一个键，因此先校验再查账。
    return (type(key) is int and key >= 0) or (type(key) is str and bool(key.strip()))

class Budget:
    def __init__(self):
        self.lock = Lock()
        self.remaining = 2400
        self.pending = {}
        self.settled = {}
        self.overruns = {}

    def reserve(self, request, limit):
        with self.lock:
            if not valid_id(request):
                return False
            if self.overruns or request in self.pending or request in self.settled:
                return False
            if type(limit) is not int or not 0 < limit <= min(1000, self.remaining):
                return False
            self.pending[request] = limit
            self.remaining -= limit
            return True

    def settle(self, request, actual):
        with self.lock:
            if not valid_id(request):
                raise ValueError("无效请求编号")
            if request not in self.pending and request not in self.settled:
                raise ValueError("未知请求编号")
            if actual is None:
                return False  # 没有最终回执，保持预留。
            if type(actual) is not int or actual < 0:
                raise ValueError("无效用量")
            if request in self.settled:
                return self.settled[request] == actual and request not in self.overruns
            limit = self.pending.pop(request)
            self.remaining += limit - actual
            self.settled[request] = actual
            if actual > limit:
                self.overruns[request] = actual - limit
                return False  # 必须保留真实消耗，不能按预留上限截断。
            return True

probe = Budget()
for key in (0, 1):
    test.assertTrue(probe.reserve(key, 300))
for invalid in (False, True, 1.0, 3.0, -1, " ", [], None):
    test.assertFalse(probe.reserve(invalid, 100))
    try:
        probe.settle(invalid, 80)
    except ValueError:
        pass
    else:
        raise AssertionError("无效编号不能结算其他请求")
    test.assertEqual(probe.remaining, 1800)
    test.assertEqual(probe.pending, {0: 300, 1: 300})
    test.assertFalse(probe.settled)
    test.assertFalse(probe.overruns)

b = Budget()
for i, used in enumerate([700, 800]):
    test.assertTrue(b.reserve(i, 1000))
    test.assertTrue(b.settle(i, used))
test.assertTrue(b.settle(1, 800))
test.assertEqual(b.remaining, 900)
spent = sum(b.settled.values())
available = b.remaining
test.assertEqual(spent, 1500)
test.assertFalse(b.reserve(2, 901))
gate = Barrier(2)
def checkout(i):
    gate.wait(timeout=5)
    return b.reserve(i, 900)

with ThreadPoolExecutor(max_workers=2) as pool:
    accepted = list(pool.map(checkout, [2, 3]))
test.assertEqual(sum(accepted), 1)
test.assertEqual(b.remaining, 0)
winner = 2 if accepted[0] else 3
test.assertFalse(b.settle(winner, None))
test.assertEqual(b.pending, {winner: 900})
test.assertFalse(b.settle(1, 801))
test.assertEqual(b.remaining, 0)
over = Budget()
test.assertTrue(over.reserve("A", 300))
test.assertTrue(over.reserve("B", 400))
test.assertFalse(over.settle("A", 3200))
test.assertFalse(over.settle("A", 3200))
test.assertEqual(over.overruns, {"A": 2900})
test.assertFalse(over.reserve("C", 1))
test.assertTrue(over.settle("B", 1))
test.assertEqual(over.remaining, -801)
for key, actual in [("B", True), ("missing", 1)]:
    try:
        over.settle(key, actual)
    except ValueError:
        continue
    raise AssertionError("无效回执不应结算")
status = "继续占用" if b.pending.get(winner) == available else "已释放"
print(f"累计 {spent}｜可预留 {available}｜用量未知{status}")
