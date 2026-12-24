"""用手工向量演示候选顺序。票种是否适用要由上层另行判断。"""

chunks = {
    "r1": ("普通票随身 1 件", (0.9, 0.1)),
    "r2": ("优享票随身 2 件", (0.2, 0.8)),
}


def rank(query):
    """两个二维向量来自人工设定，点积最高的材料仍需核对实际票种。"""

    def score(key):
        vector = chunks[key][1]
        return sum(x * y for x, y in zip(query, vector))

    return sorted(chunks, key=score, reverse=True)


assert rank((1, 0))[0] == "r1"
assert rank((0, 1))[0] == "r2"
