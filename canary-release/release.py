"""固定分组的灰度演练，分开测试路由选择、响应契约和放量建议。"""

import json
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Run:
    group: str
    version: str


def start(routes, group):
    """路由是当前策略，已分配运行持有自己的不可变快照。
    未知分组直接拒绝。"""
    version = routes[group]
    if version not in {"A", "B"}:
        raise ValueError("未知版本")
    return Run(group, version)


def finish(run):
    return "ready" if run.version == "A" else json.dumps({"status": "ready"})


def compatible(client, response):
    """文本走精确匹配，结构化结果先解析再比较。
    仅仅包含 ready 这个单词并不够。"""
    if client == "A":
        return response == "ready"
    if client != "B":
        return False
    try:
        return json.loads(response, object_pairs_hook=unique_fields) == {"status": "ready"}
    except (ValueError, TypeError):
        return False


def decision(total, failed, p95_ms, incompatible):
    """确定格式不兼容就建议回切。
    样本量、成功率与尾延迟全部合格才考虑扩大试点。"""
    if incompatible is True:
        return "rollback"
    if incompatible is not False or type(total) is not int or type(failed) is not int:
        return "hold"
    if type(p95_ms) not in (int, float) or (type(p95_ms) is float and not isfinite(p95_ms)):
        return "hold"
    if not 0 <= failed <= total or p95_ms < 0:
        return "hold"
    # 本地演练阈值，真实阈值应来自服务目标。
    if total >= 100 and failed * 100 <= total * 5 and p95_ms <= 2000:
        return "expand"
    return "hold"


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("同一对象有重复字段")
    return obj


if __name__ == "__main__":
    routes = {"stable": "A", "pilot": "A"}
    for state in ("A", "B", "A"):
        routes["pilot"] = state
        print("新请求", start(routes, "stable").version, start(routes, "pilot").version)
        if state == "B":
            waiting = start(routes, "pilot")
    print("回切前的试点任务", finish(waiting), "旧客户端可读", compatible("A", finish(waiting)))
