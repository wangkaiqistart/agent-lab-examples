from math import hypot, log
from sys import float_info
from unittest import TestCase

test = TestCase()

corpus = {"A": "接口 请求 失败", "B": "E042 订单 不存在", "C": "E042 旧版 错误 说明"}
version = {"A": 2, "B": 2, "C": 1}
docs = {k: text for k, text in corpus.items() if version[k] == 2}
vectors = {"A": (1, 0), "B": (0.8, 0.2), "C": (1, 0)}
query = (1, 0)
def unit(values):
    if not all(type(x) in (int, float) and -float_info.max <= x <= float_info.max for x in values):
        raise ValueError("分量无效")
    # 先缩放到 [-1, 1]，避免极大或极小分量使长度失真。
    scale = max(map(abs, values), default=0)
    if not scale:
        raise ValueError("不能比较零向量")
    scaled = [x / scale for x in values]
    length = hypot(*scaled)
    return [x / length for x in scaled]


def cosine(a, b):
    if len(a) != len(b):
        raise ValueError("维度不同")
    return sum(x * y for x, y in zip(unit(a), unit(b), strict=True))

def bm25(term, words):
    n = len(docs)
    df = sum(term in text.split() for text in docs.values())
    avg = sum(len(t.split()) for t in docs.values()) / n
    freq = words.count(term)
    k, b = 1.2, 0.75
    idf = log(1 + (n - df + 0.5) / (df + 0.5))
    return idf * freq * (k + 1) / (freq + k * (1 - b + b * len(words) / avg))

for x in (1.7e308, 5e-324):
    test.assertLess(abs(cosine((x, x), (x, x)) - 1), 1e-12)
for scale in (1e200, 1e-200):
    test.assertEqual(cosine((scale, 0), (scale, 0)), 1)
dense = sorted(docs, key=lambda d: -cosine(query, vectors[d]))
scores = {d: bm25("E042", text.split()) for d, text in docs.items()}
sparse = sorted((d for d in docs if scores[d] > 0), key=lambda d: -scores[d])
fused = dict.fromkeys(docs, 0.0)
for ranking in (dense, sparse):
    for rank, key in enumerate(ranking, 1):
        fused[key] += 1 / (60 + rank)
top = max(fused, key=fused.get)
test.assertNotIn("C", fused)
test.assertEqual(dense[0], "A")
test.assertEqual(top, "B")
for bad in [(1,), (0, 0), (float("nan"), 1)]:
    try:
        cosine(query, bad)
    except ValueError:
        continue
    raise AssertionError("不能比较的向量被用于排序")
gold = {"B"}
before, after = int(dense[0] in gold), int(top in gold)
print(f"向量首位 {dense[0]}｜融合首位 {top}｜Hit@1 {before} → {after}")
