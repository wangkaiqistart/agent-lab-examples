"""把模型纠错、工具执行与缓存降级隔开，避免循环次数变成隐式权限。"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator


class AgentDecision(BaseModel):
    """搜索与结束共享三字段协议。
    空值可以明确表达不适用，但不能省略键，两个动作还要分别校验字段组合。"""

    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)
    action: Literal["search_docs", "finish"]
    query: str | None
    answer: str | None

    @model_validator(mode="after")
    def paired(self):
        required, unused = (
            (self.query, self.answer)
            if self.action == "search_docs"
            else (self.answer, self.query)
        )
        if not required or unused is not None:
            raise ValueError("动作和字段组合不匹配")
        return self


def validate_decision(raw):
    """只保留字段路径和分类，不回显整个原始输入。
    协议错误进入修复流程，其他异常直接上抛。"""
    try:
        return AgentDecision.model_validate_json(raw), []
    except ValidationError as error:
        return None, [(list(x["loc"]), x["type"]) for x in error.errors()]


def decide_with_repair(ask, task, observations):
    """首次请求加两次纠正是在同一决策内。
    校验函数和模型替身都拿不到搜索工具。"""
    feedback = None
    for _ in range(3):
        raw = ask(task, tuple(observations), feedback)
        decision, issues = validate_decision(raw)
        if decision is not None:
            return decision
        # 反馈只属于本次决策，不能让下一轮把它错当成新事实。
        feedback = {"previous": raw, "issues": issues}
    return None


@dataclass(frozen=True)
class Cache:
    task: str
    version: str
    created: datetime
    answer: str

    def matches(self, task, now):
        return (
            self.task == task
            and self.version == "v1"
            and bool(self.answer.strip())
            and self.created.utcoffset() is not None
            and now.utcoffset() is not None
            and timedelta() <= now - self.created <= timedelta(minutes=5)
        )


def run(task, ask, search, now, cache=None):
    """首次检索后上下文已经改变。
    后续即使完全相同的任务命中了新鲜缓存，也必须放弃旧回答。"""
    observations = []
    for _ in range(3):
        decision = decide_with_repair(ask, task, observations)
        if decision is None:
            if not observations and cache and cache.matches(task, now):
                return "degraded", cache.answer
            return "failed", None
        if decision.action == "finish":
            return "completed", decision.answer
        # 唯一执行点。即使查到空列表，也记为一次新观察。
        observations.append(search(decision.query))
    return "limit", None


if __name__ == "__main__":
    from unittest.mock import Mock

    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for cache in [None, Cache("查询", "v1", now, "缓存摘要")]:
        ask = Mock(return_value='{"action":"search_docs","answer":null}')
        search = Mock()
        result = run("查询", ask, search, now, cache)
        print(result[0], "生成", ask.call_count, "搜索", search.call_count)
