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
    start, end = map(json.loads, path.read_text(encoding="utf-8").splitlines())
    for field in ("run_id", "tool_call_id"):
        if not start[field] or start[field] != end[field]:
            raise ValueError("事件不属于同一调用")
    if (start["event"], start["tool"], end["event"], end["status"]) != (
        "start",
        "policy_search",
        "end",
        200,
    ):
        raise ValueError("调用未成功")
    return end["candidates"]


def select_evidence(keys, day, client, *, legacy=False):
    """用业务日期和客户快照筛出适用集合。
    起始日包含、截止日不含，最后才按原相关性选取。"""
    if legacy:
        # 对照组故意只看相关性，保留原行为以便复现。
        return keys[0] if keys else None
    if len(client) != 3 or not all(client):
        raise ValueError("缺少客户条件")
    for key in keys:
        rule = CATALOG[key]
        if rule.start <= day < rule.end and rule.scope == client:
            return key
    return None


if __name__ == "__main__":
    keys = load(Path(__file__).with_name("events.jsonl"))
    for old in [True, False]:
        selected = select_evidence(keys, date(2025, 1, 1), CLIENT, legacy=old)
        print("相关性优先" if old else "适用性优先", selected, f"{CATALOG[selected].discount}%")
