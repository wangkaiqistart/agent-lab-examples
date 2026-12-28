"""小到可以手算的检索器。为避免分词规则掩盖排序，输入已经切成词。"""

from collections import Counter
from math import log


def bm25(query, docs, k1=1.2, b=0.75):
    """按包含词项的文档数衡量稀有程度，按长度修正词频。
    只保留分数大于零的文档。"""
    if not docs:
        return []
    average = sum(map(len, docs.values())) / len(docs)
    if not average:
        return []
    scores = {}
    for term in dict.fromkeys(query):
        n = sum(term in tokens for tokens in docs.values())
        idf = log(1 + (len(docs) - n + 0.5) / (n + 0.5))
        for key, tokens in docs.items():
            frequency = tokens.count(term)
            if frequency:
                penalty = k1 * (1 - b + b * len(tokens) / average)
                scores[key] = scores.get(key, 0) + idf * frequency * (k1 + 1) / (
                    frequency + penalty
                )
    return sorted(scores, key=scores.get, reverse=True)


def vector_rank(query, vectors):
    """向量预先指定，用点积排序。维数不相等时直接报错，避免静默截短。"""

    def score(key):
        return sum(a * b for a, b in zip(query, vectors[key], strict=True))

    return sorted(vectors, key=score, reverse=True)


def rrf_fuse(*lists, constant=60):
    """每一路每个节点只计一次，每次贡献一除以常数加名次的和。
    同分按文档编号排序，不让两路返回的先后顺序改变截断结果。"""
    if constant < 0:
        raise ValueError("融合常数不能为负")
    scores = Counter()
    for ranking in lists:
        for position, key in enumerate(dict.fromkeys(ranking), 1):
            scores[key] += 1 / (constant + position)
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


def metrics(ranking, expected, k):
    """一个问题需要两份证据，只找到一份时命中为一，召回率只有一半。"""
    from itertools import islice

    # 标注可能只允许遍历一次。分子和分母必须使用同一份集合。
    gold = set(expected) if expected is not None else set()
    if not gold or type(k) is not int or k < 1:
        raise ValueError("需要非空标注与正整数 k")
    found = set(islice(ranking, k)) & gold
    return int(bool(found)), len(found) / len(gold)


def verify(evidence, index, topic, minutes):
    """用人工标注的对象和时长核对回答。
    越界编号与编号有效但事实不符返回不同原因。"""
    if type(index) is not int or not 1 <= index <= len(evidence):
        return "out_of_range"
    # 一次只验证一个人工标注的事实，无法推广到任意自然语言推断。
    if type(minutes) is not int or evidence[index - 1] != (topic, minutes):
        return "unsupported"
    return "supported"


if __name__ == "__main__":
    words = {"A": ["支付", "会话"], "B": ["登录", "会话"], "C": ["SESSION_TTL_SECONDS"]}
    vectors = {"A": (0.4, 0.6), "B": (0.9, 0.1), "C": (0.2, 0.8)}
    print("词项", bm25(["SESSION_TTL_SECONDS"], words), "点积", vector_rank((1, 0), vectors))
    fused = rrf_fuse(["A", "B"], ["C", "B"])
    print("指定榜单融合", [(k, round(score, 5)) for k, score in fused])
    print("需要 A 和 B，取一条", metrics([k for k, _ in fused], {"A", "B"}, 1))
    for cite, minutes in [(1, 30), (1, 60), (9, 30)]:
        print(cite, minutes, verify([("登录", 30)], cite, "登录", minutes))
