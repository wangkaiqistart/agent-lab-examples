from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Annotated, Literal
import json

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError, model_validator

Team = Literal["account", "billing", "technical"]
SCHEMA_VERSION = "ticket-decision-v1"
Question = Annotated[str, Field(min_length=5, max_length=300)]


class TicketDecision(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, extra="forbid")
    action: Literal["ask_user", "route_to_team"]
    team: Team | None
    question: Question | None
    summary: str = Field(min_length=5, max_length=200)

    @model_validator(mode="after")
    def paired(self):
        actual = (self.team is not None, self.question is not None)
        routing = self.action == "route_to_team"
        if actual != (routing, not routing):
            raise ValueError("转交只填团队，追问只填问题")
        return self

@dataclass(frozen=True)
class ValidationIssue:
    path: str
    code: str
    message: str


@dataclass
class ValidationResult:
    decision: TicketDecision | None = None
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def valid(self):
        return self.decision is not None


def validate_output(raw_output):
    try:
        return ValidationResult(decision=TicketDecision.model_validate_json(raw_output))
    except ValidationError as error:
        issues = []
        for problem in error.errors(include_input=False, include_context=False):
            name = problem["loc"][0] if problem["loc"] else "$"
            path = name if name in TicketDecision.model_fields else "$"
            code = problem["type"]
            hint = {
                "missing": "补齐必填键，包括值为空的键",
                "value_error": "转交仅填团队，追问仅填问题",
                "json_invalid": "需要一个完整 JSON 对象",
                "extra_forbidden": "删除未定义的字段",
            }.get(code, "核对字段类型、长度或枚举")
            issues.append(ValidationIssue(path, code, hint))
        return ValidationResult(issues=issues)

class SequenceModel:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.requests = []

    def __call__(self, messages, schema):
        self.requests.append((messages, schema))
        return next(self.outputs)


class StructuredOutputFailure(Exception):
    def __init__(self, attempts):
        self.attempts = tuple(attempts)
        super().__init__(f"{len(attempts)} 份候选都未通过校验")


def build_repair_message(issues):
    return "\n".join(f"{x.path} [{x.code}] {x.message}" for x in issues)


def decide_with_repair(task, call_model, max_repairs=2):
    if type(max_repairs) is not int or max_repairs < 0:
        raise ValueError("修复次数只能是非负整数")
    rule = "核对投诉，转交只填团队，追问只填问题。未用的字段写 null。"
    rejected = []
    while len(rejected) <= max_repairs:
        messages = [{"role": "system", "content": rule},
                    {"role": "user", "content": task}]
        if rejected:
            hint = build_repair_message(rejected[-1])
            messages.append({"role": "user", "content": "请修正以下问题\n" + hint})
        checked = validate_output(call_model(messages, TicketDecision.model_json_schema()))
        if checked.valid:
            return checked.decision, len(rejected) + 1
        rejected.append(checked.issues)
    raise StructuredOutputFailure(rejected)

class CachedDecision(BaseModel):
    task_key: str
    scope: str
    schema_version: str
    created_at: datetime
    decision: TicketDecision


@dataclass(frozen=True)
class DecisionResult:
    status: Literal["ok", "failed", "degraded"]
    source: Literal["cache", "model", "none"]
    model_calls: int
    decision: TicketDecision | None = None
    message: str | None = None


def task_key(task):
    return sha256(task.encode("utf-8")).hexdigest()


def read_valid_cache(cached, task, *, scope, now=None, max_age=timedelta(minutes=10)):
    if cached is None or not isinstance(scope, str) or not scope.strip():
        return None
    identity = (task_key(task), scope, SCHEMA_VERSION)
    if (cached.task_key, cached.scope, cached.schema_version) != identity:
        return None
    at = datetime.now(UTC) if now is None else now
    if cached.created_at.utcoffset() is None or at.utcoffset() is None:
        return None
    if not timedelta() <= at - cached.created_at <= max_age:
        return None
    # 重新按当前协议校验，不能只相信缓存上的版本号。
    if not isinstance(cached.decision, TicketDecision):
        return None
    checked = validate_output(cached.decision.model_dump_json())
    return checked.decision


def safe_decide(task, call_model, cached=None, *, scope=None, now=None):
    try:
        item, count = decide_with_repair(task, call_model)
    except StructuredOutputFailure as failure:
        count = len(failure.attempts)
        previous = read_valid_cache(cached, task, scope=scope, now=now)
        if previous is None:
            return DecisionResult("failed", "none", count, message="需人工核对")
        return DecisionResult("degraded", "cache", count, previous, "仅供复核的旧建议")
    return DecisionResult("ok", "model", count, item)


def main():
    task = "订单 Ab1 付款后状态未更新"
    at = datetime(2026, 1, 1, 12, tzinfo=UTC)
    scope = "shop-a:billing"
    good = TicketDecision(action="route_to_team", summary="客户反馈扣款异常",
                          team="billing", question=None)
    valid = good.model_dump_json()
    invalid = good.model_dump_json(exclude={"question"})
    cached = CachedDecision(scope=scope, schema_version=SCHEMA_VERSION,
                            task_key=task_key(task), decision=good, created_at=at)

    received = []
    def check(samples, expected, count, prior=None):
        model = SequenceModel(samples)
        result = safe_decide(task, model, prior, scope=scope, now=at)
        assert result.status == expected
        assert result.model_calls == len(model.requests) == count
        assert (result.decision is None) == (expected == "failed")
        if result.decision is not None:
            received.append((result.source, result.decision))
        if count > 1:
            first, second = [row[0] for row in model.requests[:2]]
            assert first == second[:2] and "question [missing]" in second[-1]["content"]
        print(expected, result.source, count)

    check([valid], "ok", 1)
    check([invalid, valid], "ok", 2)
    check([invalid] * 3, "degraded", 3, cached)
    assert received == [("model", good), ("model", good), ("cache", good)]
    check([invalid] * 3, "failed", 3)
    assert len(received) == 3

    ask = dict(action="ask_user", summary="需核实扣款订单", team=None,
               question="能提供订单号吗？")
    assert validate_output(TicketDecision(**ask).model_dump_json()).valid
    for broken in (dict(ask, question=" " * 5), dict(ask, summary=" " * 5),
                   dict(ask, team="billing"), dict(ask, approved=True)):
        assert not validate_output(json.dumps(broken)).valid
    assert not validate_output("{").valid
    def timeout(messages, schema):
        raise TimeoutError("传输中断")

    try:
        safe_decide(task, timeout, cached, scope=scope, now=at)
    except TimeoutError:
        pass
    else:
        raise AssertionError("传输失败被错误地当成候选校验错误")

    assert read_valid_cache(cached, task.replace("Ab1", "AB1"), scope=scope, now=at) is None
    for other in (None, " ", "shop-b:billing"):
        assert read_valid_cache(cached, task, scope=other, now=at) is None
    assert read_valid_cache(cached, task, scope=scope, now=at + timedelta(minutes=10)) == good
    for age in (-1, 601):
        assert read_valid_cache(cached, task, scope=scope, now=at + timedelta(seconds=age)) is None
    for change in ({"schema_version": "old"}, {"created_at": at.replace(tzinfo=None)},
                   {"decision": good.model_copy(update={"team": None})}):
        entry = cached.model_copy(update=change)
        assert read_valid_cache(entry, task, scope=scope, now=at) is None


if __name__ == "__main__":
    main()
