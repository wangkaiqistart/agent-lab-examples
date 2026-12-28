from math import hypot, isfinite, log

corpus = {"A": "接口 请求 失败", "B": "E042 订单 不存在", "C": "E042 旧版 错误 说明"}
version = {"A": 2, "B": 2, "C": 1}
docs = {k: text for k, text in corpus.items() if version[k] == 2}
vectors = {"A": (1, 0), "B": (0.8, 0.2), "C": (1, 0)}
query = (1, 0)
def cosine(a, b):
    if not all(type(x) in (int, float) and isfinite(x) for x in (*a, *b)):
        raise ValueError("分量无效")
    left, right = hypot(*a), hypot(*b)
    if not left or not right or len(a) != len(b):
        raise ValueError("需要两个同维度的非零向量")
    # 先归一化再求点积，避免两个长度相乘时溢出或下溢。
    return sum((x / left) * (y / right) for x, y in zip(a, b, strict=True))

def bm25(term, words):
    n = len(docs)
    df = sum(term in text.split() for text in docs.values())
    avg = sum(len(t.split()) for t in docs.values()) / n
    freq = words.count(term)
    k, b = 1.2, 0.75
    idf = log(1 + (n - df + 0.5) / (df + 0.5))
    return idf * freq * (k + 1) / (freq + k * (1 - b + b * len(words) / avg))

for scale in (1e200, 1e-200):
    assert cosine((scale, 0), (scale, 0)) == 1
dense = sorted(docs, key=lambda d: -cosine(query, vectors[d]))
scores = {d: bm25("E042", text.split()) for d, text in docs.items()}
sparse = sorted((d for d in docs if scores[d] > 0), key=lambda d: -scores[d])
fused = dict.fromkeys(docs, 0.0)
for ranking in (dense, sparse):
    for rank, key in enumerate(ranking, 1):
        fused[key] += 1 / (60 + rank)
top = max(fused, key=fused.get)
assert "C" not in fused and dense[0] == "A" and top == "B"
for bad in [(1,), (0, 0), (float("nan"), 1)]:
    try:
        cosine(query, bad)
    except ValueError:
        continue
    raise AssertionError("不能比较的向量被用于排序")
gold = {"B"}
before, after = int(dense[0] in gold), int(top in gold)
print(f"向量首位 {dense[0]}｜融合首位 {top}｜Hit@1 {before} → {after}")
