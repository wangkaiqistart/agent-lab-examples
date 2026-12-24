"""所有延迟统一为毫秒。离散观测只代表输入的样本，不推测设备规格。"""

from dataclasses import dataclass
from math import ceil


def timing(tokens, end):
    """首输出相对请求开始测量，后续只比较相邻时刻。
    最后一个输出之后可能还有协议收尾。"""
    if not tokens or any(type(t) is not int or t < 0 for t in [*tokens, end]):
        raise ValueError("需要非负时刻及至少一个输出")
    if sorted(tokens) != list(tokens) or tokens[-1] > end:
        raise ValueError("时间顺序错误")
    gaps = [b - a for a, b in zip(tokens, tokens[1:])]
    # 一个 Token 时没有间隔，填 0 会让跨请求均值偏低。
    return dict(ttft=tokens[0], itl=gaps, tpot=sum(gaps) / len(gaps) if gaps else None, e2e=end)


def p95(samples):
    """本例使用最近秩法，对空样本保留未知。
    不同监控平台的插值口径要另行核对。"""
    if not samples:
        return None
    return sorted(samples)[ceil(len(samples) * 0.95) - 1]


@dataclass(frozen=True)
class Load:
    concurrency: int
    throughput: int
    first: int
    completed: int
    error_rate: float


def capacity(rows):
    """延迟允许等于上限，错误率必须严格低于百分之一。"""
    eligible = [
        r.concurrency
        for r in rows
        if r.first <= 1000 and r.completed <= 10000 and 0 <= r.error_rate < 0.01
    ]
    return max(eligible, default=None)


if __name__ == "__main__":
    print(timing([400, 450, 530, 580], 580))
    print("单次输出", timing([400], 409))
    rows = [Load(2, 74, 300, 5000, 0), Load(4, 128, 600, 8000, 0), Load(8, 161, 1400, 12000, 0)]
    print("已测并发中最高合格档", capacity(rows))
