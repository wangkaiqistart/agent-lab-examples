"""已召回候选的选择与引用校验。每条的预算成本由夹具给出。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    source: str
    dept: str
    version: str
    cost: int
    priority: int
    minutes: int | None
    text: str


def select(rows, dept, version, window, reserved):
    """先筛范围与版本，再选规则和可选背景，最后还原原顺序。"""
    if not dept or not version or any(type(n) is not int or n < 0 for n in (window, reserved)):
        raise ValueError("范围或预算无效")
    allowed = [c for c in rows if c.dept == dept and c.version == version]
    if len({c.source for c in allowed}) != len(allowed):
        raise ValueError("来源编号重复")
    if any(type(c.cost) is not int or c.cost <= 0 for c in allowed):
        raise ValueError("片段成本无效")
    required = [c for c in allowed if c.minutes is not None]
    if not required:
        return "no_rule", []
    if any(type(c.minutes) is not int or c.minutes <= 0 for c in required):
        raise ValueError("制度时长必须是正整数")
    if len({c.minutes for c in required}) > 1:
        return "conflict", []
    left = window - reserved - sum(c.cost for c in required)
    if left < 0:
        return "too_large", []
    picked = {c.source for c in required}
    extra = [c for c in allowed if c.minutes is None]
    for item in sorted(extra, key=lambda c: -c.priority):
        if item.cost <= left:
            picked.add(item.source)
            left -= item.cost
    return "ready", [c for c in allowed if c.source in picked]


def render(selected):
    # 只给最终送入上下文的片段编号，保留真正的出处。
    return "\n".join(f"[{i}] {c.source} {c.text}" for i, c in enumerate(selected, 1))


def verify(selected, minutes, cites):
    """每个编号都须支持同一条时长主张。只核对事先标注的单个事实。"""
    # 一次性输入也要同时检查编号和内容，不能在第一轮校验后丢失引用。
    cites = tuple(cites)
    if not cites:
        return "missing"
    if any(type(i) is not int or not 1 <= i <= len(selected) for i in cites):
        return "out_of_range"
    if type(minutes) is not int or any(selected[i - 1].minutes != minutes for i in cites):
        return "unsupported"
    return "supported"


def sample():
    """最高优先级的 30 分钟属于开发部，另一份 30 分钟已经过期。
    两条都不能用来解释运维部 v2。"""
    return [
        Chunk("dev.md", "dev", "v2", 40, 9, 30, "开发部会话有效期为 30 分钟。"),
        Chunk("old.md", "ops", "v1", 40, 8, 30, "运维部旧版有效期为 30 分钟。"),
        Chunk("entry.py", "ops", "v2", 20, 3, None, "登录入口调用过期检查。"),
        Chunk("ops.md", "ops", "v2", 40, 1, 10, "运维部会话有效期为 10 分钟。"),
        Chunk("note.md", "ops", "v2", 30, 2, None, "补充说明只讨论日志格式。"),
    ]


def demo():
    status, chosen = select(sample(), "ops", "v2", 100, 40)
    print(status, sum(c.cost for c in chosen), "单位")
    print(render(chosen))
    for minutes, cites in [(10, [2]), (30, [2]), (10, [3])]:
        print(minutes, cites, verify(chosen, minutes, cites))
    print("窗口缩到 79", select(sample(), "ops", "v2", 79, 40)[0])


if __name__ == "__main__":
    demo()
