from dataclasses import dataclass, replace
from math import isfinite
from random import uniform
from time import monotonic, sleep
from typing import Protocol
from uuid import uuid4

from pydantic import BaseModel, ValidationError


@dataclass(frozen=True, slots=True)
class ModelOptions:
    """这组范围属于工单练习，切换供应商要复查支持的参数。"""
    temperature: float = 0.1
    top_p: float | None = None
    max_tokens: int = 128

    def validate(self):
        if type(self.max_tokens) is not int or self.max_tokens < 1:
            raise ValueError("max_tokens 必须是正整数")
        temp, p = self.temperature, self.top_p
        if type(temp) not in (float, int) or not 0 <= temp <= 2:
            raise ValueError("temperature 须在 0 到 2 之间")
        if p is not None and (type(p) not in (float, int) or not 0 < p <= 1):
            raise ValueError("top_p 须大于 0 且不超过 1")

@dataclass(frozen=True)
class ModelRequest:
    rules: str
    task: str
    options: ModelOptions = ModelOptions()

    def fits(self, count=len, window=1024, overhead=64, margin=32):
        # 离线用字符数演示。接入模型时换成目标模型的计数方式。
        used = count(self.rules) + count(self.task)
        return used + self.options.max_tokens + overhead + margin <= window

@dataclass(frozen=True)
class ModelResult:
    stop_reason: str
    text: str | None = None
    error_code: str | None = None
    request_id: str | None = None
    usage: int | None = None
    retry_after: float = 0

    @property
    def retryable(self):
        return self.error_code in {"timeout", "rate_limited", "overloaded"}


class ModelProvider(Protocol):
    def generate(self, request: ModelRequest, timeout: float) -> ModelResult: ...


@dataclass
class Outcome:
    trace_id: str
    history: list[ModelResult]
    value: BaseModel | None = None
    error: str | None = None

def call_with_policy(
    provider: ModelProvider,
    request: ModelRequest,
    schema,
    *,
    attempts=3,
    seconds=2,
    clock=monotonic,
    wait=sleep,
    count=len,
):
    request.options.validate()
    if any(not isinstance(s, str) or not s.strip() for s in (request.rules, request.task)):
        raise ValueError("规则和任务都不能为空")
    if type(attempts) is not int or attempts < 1:
        raise ValueError("尝试次数必须是正整数")
    if type(seconds) not in (int, float) or not isfinite(seconds) or seconds <= 0:
        raise ValueError("总时限必须是有限正数")
    deadline = clock() + seconds
    run = Outcome(uuid4().hex, [])
    corrected = False

    for number in range(1, attempts + 1):
        # 首发、临时重试和字段纠错都占用同一份预算。
        if not request.fits(count):
            run.error = "input_budget"
            break
        left = deadline - clock()
        if left <= 0:
            run.error = "deadline"
            break

        reply = provider.generate(request, timeout=left)
        run.history.append(reply)
        if clock() >= deadline:
            run.error = "deadline"
            break
        if reply.error_code:
            run.error = reply.error_code
            if not reply.retryable or number == attempts:
                break
            pause = max(reply.retry_after, 0.05 * 2 ** min(number - 1, 4) + uniform(0, 0.01))
            if clock() + pause >= deadline:
                run.error = "deadline"
                break
            wait(pause)
            continue

        try:
            run.value = schema.model_validate_json(reply.text)
            run.error = None
            break
        except ValidationError as exc:
            issue = exc.errors(include_input=False)[0]
            field = ".".join(map(str, issue["loc"])) or "JSON"
            # 只回传已知字段名和错误类型，避免把候选内容拼进指令。
            if field not in schema.model_fields:
                field = "JSON"
            run.error = f"{field}: {issue['type']}"
            run.history[-1] = replace(reply, error_code=run.error)
            if corrected or number == attempts:
                break
            corrected = True
            request = replace(request, rules=request.rules + "\n请修正 " + run.error)
    return run
