"""从逻辑名选一次路由。按能力、冷却、费用上限选取，保留拒绝原因。"""

from collections import defaultdict
from pathlib import Path

import yaml


class Pool:
    def __init__(self):
        self.rules = yaml.safe_load(Path(__file__).with_name("capabilities.yaml").read_text())[
            "aliases"
        ]
        self.offsets = defaultdict(int)
        self.trace = []
        self.until = {}

    def select(self, alias, feature, now, limit):
        active = []
        spare = []
        reasons = {}
        for item in self.rules.get(alias, []):
            key = item["name"]
            if feature not in item["features"]:
                reasons[key] = "unsupported"
            elif self.until.get(key, 0) > now:
                reasons[key] = "cooldown"
            elif item["price"] > limit:
                reasons[key] = "over_budget"
            elif item.get("fallback"):
                spare.append(key)
            else:
                active.extend([key] * item["weight"])
        if active:
            scope = (alias, feature, tuple(active))
            start = self.offsets[scope] % len(active)
            self.offsets[scope] += 1
            active = active[start:] + active[:start]
        paths = list(dict.fromkeys(active + spare))
        self.trace.append(
            {"requested": alias, "feature": feature, "paths": paths, "excluded": reasons}
        )
        return paths

    def execute(self, send, *, run, step, now, feature="chat", alias="agent-default", limit=4):
        """非流式任务。一次实际尝试对应一条计量记录，超时没有用量回执。"""
        if feature not in ("chat", "json"):
            raise ValueError("此处只接受非流式模式")
        paths = self.select(alias, feature, now, limit)
        for name in paths:
            event = {
                "run": run,
                "step": step,
                "attempt": len(self.trace),
                "resolved": name,
                "units": None,
            }
            self.trace.append(event)
            try:
                text, units = send(name)
            except TimeoutError:
                event["status"] = "timeout"
                self.until[name] = now + 30
                continue
            if type(units) is not int or units < 0:
                event["status"] = "invalid_usage"
                raise ValueError("用量无效")
            event.update(status="ok", units=units)
            return text
        raise RuntimeError("no_route")


if __name__ == "__main__":
    pool = Pool()
    print("普通", [pool.select("agent-default", "chat", 0, 4)[0] for _ in range(6)])
    print("结构化", pool.select("agent-default", "json", 0, 4))
    print("排除", pool.trace[-1]["excluded"])
