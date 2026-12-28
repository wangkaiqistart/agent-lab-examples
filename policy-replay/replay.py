"""只改变证据筛选，其余输入固定。历史问题按原业务日期回答。"""

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Policy:
    start: date
    end: date
    scope: tuple[str, str, str]
    discount: int


CLIENT = ("华东", "零售", "标准")
CATALOG = {
    "P-old": Policy(date(2024, 1, 1), date(2025, 1, 1), CLIENT, 15),
    "P-current": Policy(date(2025, 1, 1), date(2026, 1, 1), CLIENT, 10),
}


def load(path):
    """核对运行和调用编号以及结束状态。
    记录不完整时不能把未完成当作空结果。"""
    lines = path.read_text(encoding="utf-8").splitlines()
    start, end = (json.loads(line, object_pairs_hook=unique_fields) for line in lines)
    if not isinstance(start, dict) or not isinstance(end, dict):
        raise ValueError("起止记录都需要事件对象")
    for field in ("run_id", "tool_call_id"):
        key = start.get(field)
        if not isinstance(key, str) or not key.strip() or key != end.get(field):
            raise ValueError("事件不属于同一调用")
    if (start.get("event"), start.get("tool"), end.get("event"), end.get("status")) != (
        "start",
        "policy_search",
        "end",
        200,
    ):
        raise ValueError("调用未成功")
    keys = end.get("candidates")
    if not isinstance(keys, list) or any(not isinstance(k, str) or k not in CATALOG for k in keys):
        raise ValueError("候选列表缺失或无法识别")
    return keys


def select_evidence(keys, day, client, *, legacy=False):
    """用业务日期和客户快照筛出适用集合。
    起始日包含、截止日不含，最后才按原相关性选取。"""
    if legacy:
        # 对照组故意只看相关性，保留原行为以便复现。
        return keys[0] if keys else None
    if not isinstance(client, (list, tuple)) or len(client) != 3:
        raise ValueError("缺少客户条件")
    if not all(isinstance(field, str) and field.strip() for field in client):
        raise ValueError("缺少客户条件")
    # JSON 中的数组会读成列表，统一成与政策快照相同的元组再比较。
    client = tuple(client)
    for key in keys:
        rule = CATALOG[key]
        if rule.start <= day < rule.end and rule.scope == client:
            return key
    return None


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("同一对象有重复字段")
    return obj


if __name__ == "__main__":
    keys = load(Path(__file__).with_name("events.jsonl"))
    for old in [True, False]:
        selected = select_evidence(keys, date(2025, 1, 1), CLIENT, legacy=old)
        print("相关性优先" if old else "适用性优先", selected, f"{CATALOG[selected].discount}%")
