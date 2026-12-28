from math import hypot
from sys import float_info


def windows(text, size=500, overlap=100):
    if type(size) is not int or type(overlap) is not int or not 0 <= overlap < size:
        raise ValueError("需要 0 ≤ 重叠长度 < 块长")
    for offset in range(0, len(text), size - overlap):
        yield text[offset:offset + size]
        if offset + size >= len(text):
            break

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

# 编号、版本、票种、字段、原文、手工向量。表格在建库时按完整行保留。
rows = [
    ("r0", 1, "普通票", "随身", "普通票随身 2 件", (1, 0)),
    ("r1", 2, "普通票", "随身", "普通票随身 1 件", (0.9, 0.1)),
    ("r2", 2, "优享票", "随身", "优享票随身 2 件", (0.2, 0.8)),
]


def answer(ticket, field, query, *, version=2, k=3):
    # Python 中 True == 1，未经校验的开关会误选旧版规则。
    if type(version) is not int or version < 1:
        raise ValueError("版本应为正整数")
    if type(k) is not int or k < 1:
        raise ValueError("K 应为正整数")
    if not ticket.strip():
        return "请补充票种"
    hits = []
    for key, rev, kind, name, text, vec in rows:
        if (rev, kind, name) == (version, ticket, field):
            hits.append((cosine(query, vec), key, text))
    selected = sorted(hits, reverse=True)[:k]
    return "；".join(f"{text} [{key}]" for _, key, text in selected) or "资料不足"


if __name__ == "__main__":
    text = "规则更新。普通票随身 1 件"
    assert not any("普通票随身" in t for t in windows(text, 8, 0))
    assert any("普通票随身" in t for t in windows(text, 8, 4))
    for x in (1.7e308, 5e-324):
        assert abs(cosine((x, x), (x, x)) - 1) < 1e-12
    assert answer("普通票", "随身", (1, 0)) == "普通票随身 1 件 [r1]"
    assert answer("普通票", "随身", (1, 0), version=1) == "普通票随身 2 件 [r0]"
    assert answer("普通票", "随身", (1, 0), version=3) == "资料不足"
    for invalid in (True, False, 1.0, "1", 0, -1, None):
        try:
            answer("普通票", "随身", (1, 0), version=invalid)
        except ValueError:
            continue
        raise AssertionError("无效版本不能命中历史规则")
    assert answer("优享票", "随身", (0, 1)) == "优享票随身 2 件 [r2]"
    assert answer("普通票", "托运", (1, 0)) == "资料不足"
    assert answer("", "随身", (0, 1)) == "请补充票种"
    for run in (lambda: cosine((0, 0), (1, 0)), lambda: cosine((1,), (1, 2)),
                lambda: list(windows("文本", 2, 2))):
        try:
            run()
        except ValueError:
            continue
        raise AssertionError("无效输入未拦住")
    print(answer("普通票", "随身", (1, 0)))
