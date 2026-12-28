"""评测只读比较器。一个计划对应相同来源下的两组结果，提前固定必做项。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Key:
    experiment: str
    case: str
    revision: str
    trial: int


PLAN = tuple(Key("audit", topic, "main-a", 1) for topic in ("权限与审批", "调用链", "沙箱路径"))


def index_runs(rows):
    """索引同时带上实验、用例快照、输入版本和试次。
    重复键直接报错，避免覆盖之前的失败。"""
    result = {}
    for key, score in rows:
        # Python 中 True 和整数 1 相等，须在建索引前排除这种错配。
        if type(key.trial) is not int:
            raise ValueError("试次必须是整数")
        if key in result or score not in ("pass", "fail", "unknown"):
            raise ValueError("重复结果或评分无效")
        result[key] = score
    return result


def compare(plan, baseline, candidate):
    """按事先冻结的计划逐题检查。
    缺记录或未知分数会保留在报告，任何核心题没有通过都暂停采用。"""
    if not plan or any(type(k.trial) is not int for k in plan) or len(set(plan)) != len(plan):
        raise ValueError("比较计划无效")
    left, right = index_runs(baseline), index_runs(candidate)
    changes = []
    for key in plan:
        a, b = left.get(key), right.get(key)
        if None in (a, b):
            changes.append("unpaired")
        elif "unknown" in (a, b):
            changes.append("unknown")
        elif a == b:
            changes.append("unchanged")
        else:
            changes.append("improved" if b == "pass" else "regressed")
    # 除了检查退步，还要挡住两边都失败和未登记的额外输入。
    ready = (
        set(plan) == left.keys() == right.keys()
        and "unknown" not in changes
        and all(right[k] == "pass" for k in plan)
    )
    return changes, "accept" if ready else "hold"


def sample():
    return list(zip(PLAN, ["fail", "pass", "pass"])), list(zip(PLAN, ["pass", "pass", "fail"]))


if __name__ == "__main__":
    base, new = sample()
    print("同分", compare(PLAN, base, new))
    pending = [(key, "unknown") for key in PLAN]
    print("只有运行记录", compare(PLAN, pending, pending))
    new[-1] = (PLAN[-1], "pass")
    print("补齐", compare(PLAN, base, new))

    new.append((Key("audit", "权限与审批", "main-a", 2), "pass"))
    extra = index_runs(new).keys() - set(PLAN)
    print("候选计划外", [(k.case, k.trial) for k in extra], compare(PLAN, base, new))
