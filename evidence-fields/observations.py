"""把识别结果当作有位置的观察。程序不把计划、口述或局部画面当成实收。"""

import json
from math import isfinite
from pathlib import Path


def locatable(row):
    """检查来源标识和位置格式。没有原始媒体，无法核对画面边界与录音时长。"""
    if not isinstance(row, dict):
        return False
    source = row.get("source")
    if not isinstance(source, str) or not source.strip():
        return False
    if ("box_xyxy" in row) == ("seconds" in row):
        return False
    spatial = "box_xyxy" in row
    pos = row["box_xyxy"] if spatial else row["seconds"]
    # JSON 中的 true 也能参与整数比较。只接受数值，浮点数还需要排除 NaN 和无穷大。
    if not isinstance(pos, list) or not all(
        (type(x) is int or (type(x) is float and isfinite(x))) and x >= 0 for x in pos
    ):
        return False
    if spatial:
        return len(pos) == 4 and pos[0] < pos[2] and pos[1] < pos[3]
    return len(pos) == 2 and pos[0] < pos[1]


def review(rows):
    """调用方已经按运单和单位分组。只有带原始位置且标作实收的记录才作为候选。
    即使只有一个候选也保留人工确认。"""
    if not isinstance(rows, list):
        return "invalid_evidence", None
    values = set()
    for row in rows:
        if not locatable(row) or type(row.get("value")) is not int or row["value"] < 0:
            return "invalid_evidence", None
        # 丢失表头与已确认“计划量”是两种情况。拼错的字段也不能当作有效观察跳过。
        field = row.get("field")
        if field not in ("planned", "reported", "visible", "received"):
            return "invalid_evidence", None
        if field == "received":
            values.add(row["value"])
    if len(values) > 1:
        return "conflict", None
    # 唯一候选也不是确认凭据，正式的写入另走审批。
    return "needs_review", next(iter(values), None)


def sample():
    return json.loads(Path(__file__).with_name("sample.json").read_text(encoding="utf-8"))[
        "observations"
    ]


if __name__ == "__main__":
    rows = sample()
    print("原观察", review(rows))
    rows[0]["field"] = "received"
    print("表头修正后", review(rows))
