from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

SCHEMA_VERSION = "ticket-decision-v1"

class TicketDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    action: Literal["route_to_team", "ask_user"]
    summary: str = Field(min_length=5, max_length=200)
    team: Literal["billing", "account", "technical"] | None
    question: str | None = Field(min_length=5, max_length=300)

    @model_validator(mode="after")
    def check_action_fields(self) -> "TicketDecision":
        if self.action == "route_to_team":
            if self.team is None or self.question is not None:
                raise ValueError("route_to_team requires team only")
        if self.action == "ask_user":
            if not self.question or self.team is not None:
                raise ValueError("ask_user requires question only")
        return self

class ValidationIssue(BaseModel):
    path: str
    code: str
    message: str

class ValidationResult(BaseModel):
    valid: bool
    decision: TicketDecision | None = None
    issues: list[ValidationIssue] = Field(default_factory=list)

class RepairAttempt(BaseModel):
    call_number: int
    output_preview: str
    issues: list[ValidationIssue]

class StructuredOutputFailure(RuntimeError):
    def __init__(self, attempts: list[RepairAttempt]):
        super().__init__(f"failed after {len(attempts)} calls")
        self.attempts = attempts

class CachedDecision(BaseModel):
    task_key: str
    scope: str
    schema_version: str
    created_at: datetime
    decision: TicketDecision

class DecisionResult(BaseModel):
    status: Literal["ok", "degraded", "failed"]
    source: Literal["model", "cache", "none"]
    decision: TicketDecision | None = None
    message: str | None = None
    model_calls: int = 0

ModelCall = Callable[
    [list[dict[str, str]], dict[str, object]],
    str,
]

def validate_output(raw_output: str) -> ValidationResult:
    try:
        value = TicketDecision.model_validate_json(raw_output)
    except ValidationError as exc:
        # 根级错误没有字段路径。只给修复步骤发送位置、规则和原因。
        problems = []
        for error in exc.errors(include_input=False, include_url=False, include_context=False):
            field = ".".join(map(str, error["loc"])) or "$"
            issue = ValidationIssue(path=field, code=error["type"], message=error["msg"])
            problems.append(issue)
        return ValidationResult(valid=False, issues=problems)
    return ValidationResult(valid=True, decision=value)

def build_repair_message(issues: list[ValidationIssue]) -> str:
    details = [issue.model_dump() for issue in issues]
    return (
        "上一份输出未通过 TicketDecision 校验。\n"
        f"错误详情：{json.dumps(details, ensure_ascii=False)}\n"
        "保持任务含义不变，只修正 JSON、字段或字段组合。"
    )

def decide_with_repair(
    task: str,
    call_model: ModelCall,
    max_repairs: int = 2,
) -> tuple[TicketDecision, int]:
    messages = [
        {"role": "system", "content": "按 TicketDecision 协议分流工单。"},
        {"role": "user", "content": task},
    ]
    if type(max_repairs) is not int or max_repairs < 0:
        raise ValueError("max_repairs 必须是非负整数")
    schema = TicketDecision.model_json_schema()
    failures = []
    for number in range(1, max_repairs + 2):
        raw = call_model(messages, schema)
        checked = validate_output(raw)
        if checked.valid and checked.decision is not None:
            return checked.decision, number

        # 只在本地合成案例中保留截断内容，真实工单要先脱敏。
        attempt = RepairAttempt(call_number=number, issues=checked.issues,
                                output_preview=raw[:500])
        failures.append(attempt)
        if number <= max_repairs:
            messages.append({"role": "assistant", "content": raw[:2000]})
            hint = build_repair_message(checked.issues)
            messages.append({"role": "user", "content": hint})

    raise StructuredOutputFailure(failures)

def task_key(task: str) -> str:
    # 订单号可能区分大小写，保留输入原文。
    return sha256(task.encode("utf-8")).hexdigest()

def read_valid_cache(
    cached: CachedDecision | None,
    task: str,
    *,
    scope: str | None,
    max_age: timedelta = timedelta(minutes=10),
) -> TicketDecision | None:
    if not isinstance(scope, str) or not scope.strip() or cached is None:
        return None
    # 同一任务只有在相同授权范围与协议下才能复用。
    required = (scope, task_key(task), SCHEMA_VERSION)
    if (cached.scope, cached.task_key, cached.schema_version) != required:
        return None
    stamp = cached.created_at
    if stamp.utcoffset() is None:
        return None
    now = datetime.now(timezone.utc)
    if not now - max_age <= stamp <= now:
        return None

    try:
        return TicketDecision.model_validate(cached.decision.model_dump())
    except ValidationError:
        return None

def safe_decide(
    task: str,
    call_model: ModelCall,
    cached: CachedDecision | None = None,
    *,
    scope: str | None = None,
) -> DecisionResult:
    try:
        decision, model_calls = decide_with_repair(task, call_model)
        return DecisionResult(
            status="ok",
            source="model",
            decision=decision,
            model_calls=model_calls,
        )
    except StructuredOutputFailure as exc:
        cached_decision = read_valid_cache(cached, task, scope=scope)
        if cached_decision is not None:
            return DecisionResult(
                status="degraded",
                source="cache",
                decision=cached_decision,
                message="模型输出连续失败，当前结果来自有效缓存。",
                model_calls=len(exc.attempts),
            )
        return DecisionResult(
            status="failed",
            source="none",
            message="模型未能生成可验证的工单决策。",
            model_calls=len(exc.attempts),
        )

class SequenceModel:
    def __init__(self, outputs: list[str]) -> None:
        self.outputs = iter(outputs)

    def __call__(
        self,
        _messages: list[dict[str, str]],
        _schema: dict[str, object],
    ) -> str:
        return next(self.outputs)

CONSUMER_CALLS = 0

def consume(decision: TicketDecision) -> None:
    global CONSUMER_CALLS
    CONSUMER_CALLS += 1
    print("下游接收:", decision.model_dump())

def main() -> None:
    global CONSUMER_CALLS
    task = "我付款以后订单还是未支付，订单号 A10086。"
    valid = (
        '{"action":"route_to_team","summary":"付款后订单状态未更新",'
        '"team":"billing","question":null}'
    )
    invalid = (
        '{"action":"route_to_team","summary":"付款后订单状态未更新",'
        '"team":null,"question":null}'
    )

    direct = safe_decide(task, SequenceModel([valid]))
    assert direct.status == "ok" and direct.model_calls == 1

    repaired = safe_decide(task, SequenceModel([invalid, valid]))
    assert repaired.status == "ok" and repaired.model_calls == 2

    cached = CachedDecision(
        task_key=task_key(task),
        scope="shop-a:billing",
        schema_version=SCHEMA_VERSION,
        created_at=datetime.now(timezone.utc),
        decision=TicketDecision.model_validate_json(valid),
    )
    degraded = safe_decide(
        task,
        SequenceModel([invalid, invalid, invalid]),
        cached,
        scope="shop-a:billing",
    )
    assert task_key("订单 Ab1") != task_key("订单 AB1")
    assert read_valid_cache(cached, task, scope="shop-b:billing") is None
    assert read_valid_cache(cached, task, scope=None) is None
    expired = cached.model_copy(update={"created_at": cached.created_at - timedelta(hours=1)})
    assert read_valid_cache(expired, task, scope=cached.scope) is None
    blank = dict(action="ask_user", summary="付款状态不明确", team=None, question=" " * 5)
    assert not validate_output(json.dumps(blank)).valid
    assert degraded.status == "degraded" and degraded.source == "cache"

    before = CONSUMER_CALLS
    failed = safe_decide(
        task,
        SequenceModel([invalid, invalid, invalid]),
    )
    if failed.decision is not None:
        consume(failed.decision)
    assert failed.status == "failed"
    assert failed.decision is None
    assert CONSUMER_CALLS == before

    print("四条验收路径通过；非法输出没有进入下游。")

if __name__ == "__main__":
    main()
