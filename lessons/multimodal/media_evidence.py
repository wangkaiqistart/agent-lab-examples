from math import isfinite
from unittest import TestCase

test = TestCase()

records = [
    ("W17", "photo-1", "图片", (12, 30, 180, 72), "已签收", 0.95),
    ("W17", "audio-2", "音频", (9.5, 12.0), "尚未签收", 0.92),
    ("W17", "video-3", "视频", (42.3,), "已签收", 0.88),
    ("W18", "photo-4", "图片", (5, 6, 90, 20), "已签收", 0.80),
]


def number(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def valid_position(kind, pos):
    if not isinstance(pos, (tuple, list)) or not all(number(n) and n >= 0 for n in pos):
        return False
    if kind == "图片":
        return len(pos) == 4 and pos[0] < pos[2] and pos[1] < pos[3]
    if kind == "音频":
        return len(pos) == 2 and pos[0] < pos[1]
    return kind == "视频" and len(pos) == 1


def combine(order, rows):
    evidence = [row for row in rows if row[0] == order]
    if not evidence:
        return [], "缺少证据"
    claims = set()
    for _, source, kind, pos, claim, score in evidence:
        if (not isinstance(source, str) or not source.strip()
                or not valid_position(kind, pos)
                or not number(score) or not 0.8 <= score <= 1
                or claim not in ("已签收", "尚未签收")):
            return evidence, "待人工复核"
        claims.add(claim)
    # 即使全部一致，仍要核实原始回执。
    if len(claims) > 1:
        return evidence, "状态冲突｜待人工复核"
    return evidence, "候选：" + claims.pop()


for kind, pos, score in [
    ("图片", (8, 2, 4, 6), 1), ("音频", (2, 1), 1), ("视频", (-1,), 1),
    ("视频", (1,), 0.79), ("视频", (1,), 1.5), ("视频", (1,), float("nan")),
]:
    row = ("W18", "sample", kind, pos, "已签收", score)
    test.assertEqual(combine("W18", [row])[1], "待人工复核")

evidence, decision = combine("W17", records)
test.assertEqual(decision, "状态冲突｜待人工复核")
test.assertEqual([row[1] for row in evidence], ["photo-1", "audio-2", "video-3"])
test.assertEqual(combine("W18", records)[1], "候选：已签收")
test.assertEqual(combine("W19", records), ([], "缺少证据"))
test.assertEqual(combine("W18", [("W18", " ", "视频", (0,), "已签收", 1)])[1], "待人工复核")
print(f"证据 {len(evidence)} 条｜W17 {decision}")
