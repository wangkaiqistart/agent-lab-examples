"""用手工向量演示候选顺序。票种是否适用要由上层另行判断。"""

from math import isfinite

chunks = {
    "r1": ("普通票随身 1 件", (0.9, 0.1)),
    "r2": ("优享票随身 2 件", (0.2, 0.8)),
}


def rank(query):
    """两个二维向量来自人工设定，点积最高的材料仍需核对实际票种。"""

    # 每份材料都要与同一个向量比较。只消费一次输入，避免第二份材料拿到空序列。
    query = tuple(query)
    if len(query) != 2 or not all(type(x) in (int, float) and isfinite(x) for x in query):
        raise ValueError("需要两个有限数")

    def score(key):
        vector = chunks[key][1]
        return sum(x * y for x, y in zip(query, vector, strict=True))

    return sorted(chunks, key=score, reverse=True)


assert rank((1, 0))[0] == "r1"
assert rank((0, 1))[0] == "r2"
