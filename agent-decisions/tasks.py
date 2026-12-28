"""用有限的教学记录模拟提议、批准和状态核对。所有业务状态都在本进程内。"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Offer:
    train: str
    arrival: int
    extra: int


def transfer(offers, approved=None, receipt=None):
    """只允许上午到达的车次，审批绑定车次和补差金额。"""
    valid = [o for o in offers if 0 <= o.arrival < 12 * 60 and o.extra >= 0]
    if not valid:
        return "no_candidate", None
    best = min(valid, key=lambda o: (o.extra, o.arrival, o.train))
    if best.extra and approved != best:
        return "confirm", best
    if receipt is None:
        return "submit", best
    if receipt.get("offer") != best:
        return "reconcile", best
    complete = receipt.get("new") == "issued" and receipt.get("old") == "closed"
    return ("done" if complete else "pending"), best


def route(level, issue, *, visible=False, observations=()):
    """五个教学层级。给出任务状态和实际只读次数，无退款能力。"""
    if level == 1:
        return "policy", 0
    if level == 2:
        return ("billing" if issue == "invoice" else "support"), 0
    if level not in (3, 4, 5):
        raise ValueError("未知层级")
    if not visible:
        return "denied", 0
    if level == 3:
        return "read_order", 1
    if level == 4:
        return "warehouse_and_carrier", 2
    for n, update in enumerate(observations[:3], 1):
        if update == "received":
            return "verified", n
    return "handoff", min(3, len(observations))


@dataclass
class Release:
    version: str
    evidence: dict[str, str] = field(default_factory=dict)
    trace: list[str] = field(default_factory=list)

    def missing(self):
        """反思只指出缺项，不能凭空产生证据。"""
        return [part for part in ("api", "web") if part not in self.evidence]

    def read(self, part, fetch):
        version, diff = fetch(part)
        self.trace.append(part)
        if part in self.missing() and version == self.version and diff.strip():
            self.evidence[part] = diff

    def execute(self, fetch, budget=3):
        """计划要求先收集，再合并，读哪个模块由每次观察决定。"""
        for _ in range(budget):
            if not self.missing():
                break
            self.read(self.missing()[0], fetch)
        return "draft" if self.missing() else "ready"

    def merge(self, reports):
        """委托两个只读角色后，按版本和证据验收，不用后到结果覆盖冲突。"""
        reports = list(reports)
        if sorted(r[0] for r in reports) != ["api", "web"]:
            return "incomplete"
        if any(
            version != self.version
            or not text.strip()
            or part in self.evidence
            and self.evidence[part] != text
            for part, version, text in reports
        ):
            return "review"
        self.evidence.update((part, text) for part, _, text in reports)
        return "ready"


if __name__ == "__main__":
    tickets = [Offer("A", 740, 0), Offer("B", 700, 15)]
    print("改签", transfer(tickets))
    print("追踪", route(5, "lost", visible=True, observations=["waiting"] * 5))
    release = Release("v2")
    print("发布", release.execute(lambda name: ("v2", name + " 的差异")), release.trace)
