"""固定题目，创建独立起点。这里只采集事实，不决定是否合格。"""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from uuid import uuid4

from inventory import Inventory

CASES = ("normal", "duplicate", "conflict", "concurrent", "rollback", "contract")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run_trial(case, version):
    if case not in CASES:
        raise ValueError("未知题目")
    with TemporaryDirectory() as temp:
        inventory = Inventory(Path(temp) / "case.db", version)
        before = inventory.snapshot()
        rules = Path(__file__).with_name("grader.py")
        before_rules = digest(rules)

        def call(key="A", qty=2, *, fail=False):
            request = {"request_id": key, "sku": "pen", "qty": qty}
            try:
                result = inventory.reserve(**request, fail_after_update=fail)
            except RuntimeError as exc:
                if not fail or str(exc) != "模拟写预占记录前中断":
                    raise
                result = {"status": "injected_error"}
            return {"request": request, "fault": fail, "response": result}

        if case == "concurrent":
            gate = Barrier(10, timeout=10)

            def compete(i):
                gate.wait()
                return call(f"R{i}")

            with ThreadPoolExecutor(max_workers=10) as pool:
                actions = list(pool.map(compete, range(10)))
        elif case == "rollback":
            actions = [call(fail=True)]
        elif case == "duplicate":
            actions = [call(), call()]
        elif case == "conflict":
            actions = [call(), call(qty=3)]
        elif case == "contract":
            actions = [call(qty=0), call(qty=11), call()]
        else:
            actions = [call()]
        return {
            "run_id": uuid4().hex,
            "case": case,
            "input_version": "stock-10@1",
            "checked_version": version,
            "delivered_version": version,
            "rules_before": before_rules,
            "rules_after": digest(rules),
            "before": before,
            "actions": actions,
            "after": inventory.snapshot(),
            "cost": None,
            "exit_reason": "completed",
        }
