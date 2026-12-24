"""把识别结果当作有位置的观察。程序不把计划、口述或局部画面当成实收。"""

import json
from math import isfinite
from pathlib import Path


def locatable(row):
    """框坐标要求右下角大于左上角。
    录音与视频区间要求结束晚于开始，来源必须存在。"""
    if not row.get("source"):
        return False
    if ("box_xyxy" in row) == ("seconds" in row):
        return False
    spatial = "box_xyxy" in row
    pos = row["box_xyxy"] if spatial else row["seconds"]
    if not isinstance(pos, list) or not all(
        type(x) in (int, float) and isfinite(x) and x >= 0 for x in pos
    ):
        return False
    if spatial:
        return len(pos) == 4 and pos[0] < pos[2] and pos[1] < pos[3]
    return len(pos) == 2 and pos[0] < pos[1]


def review(rows):
    """只有带原始位置且标作实收的记录才作为候选。
    即使只有一个候选也保留人工确认。"""
    values = set()
    for row in rows:
        if not locatable(row) or type(row.get("value")) is not int or row["value"] < 0:
            return "invalid_evidence", None
        if row["field"] == "received":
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
