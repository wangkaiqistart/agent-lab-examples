records = [
    ("W17", "图片", (12, 30, 180, 72), "已签收", 0.95),
    ("W17", "音频", (9.5, 12.0), "尚未签收", 0.92),
    ("W17", "视频", (42.3,), "已签收", 0.68),
    ("W18", "图片", (5, 6, 90, 20), "已签收", 0.99),
]

from math import isfinite


def valid_position(kind, pos):
    if not isinstance(pos, (tuple, list)) or not all(
        type(n) in (int, float) and isfinite(n) and n >= 0 for n in pos
    ):
        return False
    if kind == "图片":
        return len(pos) == 4 and pos[0] < pos[2] and pos[1] < pos[3]
    if kind == "音频":
        return len(pos) == 2 and pos[0] < pos[1]
    return kind == "视频" and len(pos) == 1


def combine(order, rows=None):
    relevant = [row for row in (records if rows is None else rows) if row[0] == order]
    if not relevant:
        return [], "缺少证据"
    claims = set()
    for _, kind, pos, claim, score in relevant:
        if (not valid_position(kind, pos) or type(score) not in (int, float)
                or not 0.8 <= score <= 1 or claim not in ("已签收", "尚未签收")):
            return relevant, "待人工复核"
        claims.add(claim)
    return relevant, claims.pop() if len(claims) == 1 else "待人工复核"


for kind, pos, score in [("图片", (8, 2, 4, 6), 1), ("音频", (2, 1), 1),
                         ("视频", (-1,), 1), ("视频", (1,), 1.5), ("视频", (1,), float("nan"))]:
    assert combine("W18", [("W18", kind, pos, "已签收", score)])[1] == "待人工复核"

evidence, decision = combine("W17")
assert decision == "待人工复核" and len(evidence) == 3
assert combine("W18")[1] == "已签收"
assert combine("W19")[1] == "缺少证据"
print(f"证据 {len(evidence)} 条｜W17 状态冲突｜{decision}")
