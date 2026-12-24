"""可重复的计数与排队实验。虚拟时钟从所有任务同时入队的零时刻开始。"""

from collections import Counter
from dataclasses import dataclass
from heapq import heappop, heappush


@dataclass(frozen=True)
class Scope:
    """用不可变对象记录租户、可见范围、语料和策略版本。
    实际授权检查要独立于缓存命中。"""

    tenant: str
    grants: str
    corpus: str
    policy: str


def ask(scope, question, cache, enabled, *, authorized):
    """候选命中后仍要读原文。
    正文命中只省去读取。
    生成在三个实验里都发生一次。"""
    if authorized is not True:
        raise PermissionError("当前请求未获准")
    counts = Counter()

    def read(layer, key, compute):
        full = (scope, layer, key)
        if layer in enabled and full in cache:
            return cache[full]
        counts[layer] += 1
        value = compute()
        if layer in enabled:
            cache[full] = value
        return value

    def retrieve():
        # 两个片段分别编码，候选只保留编号，文档内容另取。
        for section in ("title", "body"):
            read("embed", (section, question), lambda: (1, 0))
        counts["rank"] += 1
        return ("A", "B", "C")

    keys = read("retrieve", question, retrieve)
    documents = [read("body", key, lambda key=key: "原文" + key) for key in keys]
    counts["generate"] += 1
    return " + ".join(documents), counts


def schedule(batch_size, slots):
    """把批任务和实时查询放进虚拟队列。
    维护最早空闲的工位，返回整批完成时刻与在线请求完成列表。"""
    if min(batch_size, slots) < 1 or any(type(n) is not int for n in (batch_size, slots)):
        raise ValueError("需要正整数")
    background = [min(batch_size, 40 - i) for i in range(0, 40, batch_size)]
    # 先提交后台批次，再提交四个不可合并的交互任务。每批固定开销 15，加每条 5。
    pool = [0] * slots
    completed = []
    for size in background + [1] * 4:
        end = heappop(pool) + 15 + 5 * size
        heappush(pool, end)
        completed.append(end)
    return len(completed), max(pool), completed[-4:]


if __name__ == "__main__":
    scope = Scope("shop", "staff", "today", "basic")
    for layer in ("embed", "retrieve", "body"):
        cache = {}
        for _ in range(2):
            _, counts = ask(scope, "退货", cache, {layer}, authorized=True)
        print(layer, "第二次", dict(sorted(counts.items())))
    for batch, slots in [(1, 1), (8, 1), (8, 4)]:
        print("批量", batch, "并发", slots, schedule(batch, slots))
