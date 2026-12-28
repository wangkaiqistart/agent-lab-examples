"""不同事件有不同分母。保留原始的分子和分母，避免把没有样本当成零。"""

from collections import Counter
from math import isfinite


def aggregate(queries, models, tools, retrieval):
    """只统计有标注的选择和检索，取消单独保留，终态的未知不能推断为人工接手。"""
    # tools 中每行分别是工具是否正常结束、选择是否符合标注。None 表示没有标注。
    queries, models, tools = list(queries), list(models), list(tools)
    # 页末的接管练习另用 ok 和 manual，直接混入会静默压低成功率或接管率。
    if any(state not in ("success", "human", "failed", "unknown") for state in queries):
        raise ValueError("业务状态须为 success、human、failed 或 unknown")
    business = Counter(queries)
    if any(
        type(ok) is not bool or (match is not None and type(match) is not bool)
        for ok, match in tools
    ):
        raise ValueError("工具结果用布尔值表示，缺少选择标注时填 None")
    finished = []
    for state, cost in models:
        if (
            type(cost) not in (int, float)
            or cost < 0
            or (type(cost) is float and not isfinite(cost))
        ):
            raise ValueError("耗时必须是非负有限数")
        if state in ("cancel", "cancelled"):
            continue
        if state not in ("success", "error"):
            raise ValueError("未知的模型状态")
        finished.append((state, cost))
    labels = [matched for _, matched in tools if matched is not None]
    hits = [target in keys[:3] for keys, target in retrieval if target is not None]
    return {
        "成功": (business["success"], len(queries)),
        "接管": (business["human"], len(queries)),
        "未知": business["unknown"],
        "模型失败": (sum(s == "error" for s, _ in finished), len(finished)),
        "模型耗时": (sum(t for _, t in finished), len(finished)),
        "取消": len(models) - len(finished),
        "选择正确": (sum(labels), len(labels)),
        "工具失败": (sum(not ok for ok, _ in tools), len(tools)),
        "检索命中": (sum(hits), len(hits)),
    }


def alerts(windows):
    """每分钟提供最近五分钟内的失败数、结束数。等待时长从首次超标时算起。"""
    since = previous = None
    for minute, failed, total in windows:
        if any(type(n) is not int for n in (minute, failed, total)):
            raise ValueError("分钟与窗口计数必须是整数")
        if not 0 <= failed <= total or (previous is not None and minute <= previous):
            raise ValueError("窗口无效")
        if previous is None or minute != previous + 1:
            since = None
        previous = minute
        # 用整数比较，避免百分比在浮点边界附近被舍入。
        if total < 50 or failed * 10 <= total:
            since = None
            yield minute, "small" if total < 50 else "clear"
        else:
            if since is None:
                since = minute
            yield minute, "firing" if minute - since >= 3 else "pending"


def sample():
    return aggregate(
        ["success", "human", "unknown"],
        [("success", 1), ("error", 3), ("cancel", 12)],
        [(True, True), (False, None)],
        [(["a"], "a"), (["b", "c", "d", "a"], "a"), ([], None)],
    )


if __name__ == "__main__":
    print("全样本统计", sample())
    windows = [(2, 4), (8, 60), (5, 60)] + [(9, 60)] * 4 + [(3, 60)]
    print(list(alerts((i, a, b) for i, (a, b) in enumerate(windows))))
