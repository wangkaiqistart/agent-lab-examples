"""本地模型网关。先实现最小差旅任务，再用故障序列检查调用边界。"""

from collections import deque
from json import dumps
from time import sleep
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

PRIMARY = "general-primary"
BACKUP = "general-backup"
QUERY = '{"query":"差旅交通费报销条件"}'


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Message(Strict):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class Prompt(Strict):
    name: str
    version: str
    variables: dict[str, str]


class LLMRequest(Strict):
    model: str
    messages: list[Message] = Field(min_length=1)
    prompt: Prompt | None = None
    response_schema: dict | None = None


class Search(Strict):
    query: str = Field(min_length=1)


class FakeProvider:
    """每次普通请求取一项，流式请求取一组。异常是事先安排好的输入。"""

    def __init__(self, answers=(), streams=()):
        self.answers = iter(answers)
        self.streams = iter(streams)

    def complete(self, model, messages):
        value = next(self.answers, QUERY)
        if isinstance(value, Exception):
            raise value
        return value, {"input_tokens": 11, "output_tokens": 7}

    def stream(self, model, messages):
        for item in next(self.streams, ["请核对", "差旅制度。"]):
            if isinstance(item, Exception):
                raise item
            yield item


def build_messages(req):
    """只识别一个模板和一个产品名。
    调用方提供的变量经过限制才进入系统消息。"""
    if req.model not in (PRIMARY, BACKUP):
        raise HTTPException(400, "unknown_model")
    rows = [msg.model_dump() for msg in req.messages]
    if p := req.prompt:
        if (p.name, p.version) != ("knowledge_decision", "v1"):
            raise HTTPException(400, "unknown_prompt_template")
        if p.variables != {"product_name": "差旅助手"}:
            raise HTTPException(400, "missing_prompt_variable")
        rows.insert(
            0,
            {
                "role": "system",
                "content": p.variables["product_name"] + "，资料不足时生成检索词。",
            },
        )
    return rows


def candidates(name):
    return [PRIMARY, BACKUP] if name == PRIMARY else [BACKUP]


def call_with_fallback(req, provider, trace, wait=sleep):
    """同一模型最多尝试两次，临时错误用完重试预算才走备用。
    内容不合法直接失败。"""
    messages = build_messages(req)
    if req.response_schema is not None:
        schema = {
            "type": "object",
            "required": ["query"],
            "properties": {"query": {"type": "string", "minLength": 1}},
        }
        if dumps(req.response_schema, sort_keys=True) != dumps(schema, sort_keys=True):
            raise HTTPException(422, "unsupported_schema")
    for model in candidates(req.model):
        for attempt in range(2):
            trace["attempts"].append(model)
            try:
                text, usage = provider.complete(model, messages)
            except (TimeoutError, ConnectionError):
                if attempt == 0:
                    wait(0.1)
                continue
            # 校验失败不是临时网络故障。不能靠不断换模型来掩盖协议错误。
            trace.update(actual_model=model, usage=usage)
            parsed = None
            if req.response_schema is not None:
                try:
                    parsed = Search.model_validate_json(text).model_dump()
                except ValidationError as exc:
                    invalid = exc.errors()[0]["type"] == "json_invalid"
                    raise HTTPException(
                        502, "invalid_json" if invalid else "schema_validation_failed"
                    ) from exc
            trace["status"] = "success"
            return dict(
                request_id=trace["request_id"], model=model, content=text, parsed=parsed
            )
    raise HTTPException(503, "model_unavailable")


def stream_with_fallback(req, messages, provider, trace):
    """首段之前可换模型，非空增量发出后只能显式报告失败。
    空字符串不能抢占这条边界。"""
    emitted = False
    for model in candidates(req.model):
        trace["attempts"].append(model)
        trace["actual_model"] = model
        try:
            for text in provider.stream(model, messages):
                if not text:
                    continue
                # yield 前先更新标记，恢复生成器时不能再选择其他来源。
                emitted = True
                yield "content.delta", text
        except (TimeoutError, ConnectionError):
            if emitted:
                break
            continue
        # 正常结束却没有正文是内容异常，不按网络故障重发。
        if not emitted:
            trace["status"] = "failed"
            yield "response.failed", "empty"
            return
        trace["status"] = "success"
        yield "response.completed", model
        return
    trace["status"] = "failed"
    yield "response.failed", "interrupted" if emitted else "unavailable"


def create_app(provider=None, wait=sleep):
    api = FastAPI()
    provider = provider or FakeProvider()
    traces = deque(maxlen=50)

    def start(req):
        # 故障路径也先记请求。跟踪信息不包含原始问题和模板变量。
        row = dict(
            request_id=uuid4().hex,
            requested_model=req.model,
            attempts=[],
            usage=None,
            status="pending",
        )
        traces.append(row)
        return row

    @api.get("/v1/traces")
    def history():
        return list(traces)

    @api.post("/v1/llm")
    def complete(req: LLMRequest):
        trace = start(req)
        try:
            return call_with_fallback(req, provider, trace, wait)
        finally:
            if trace["status"] == "pending":
                trace["status"] = "failed"

    @api.post("/v1/llm/stream")
    def stream(req: LLMRequest):
        if req.response_schema is not None:
            raise HTTPException(422, "stream_schema")
        messages = build_messages(req)
        trace = start(req)

        def frames():
            try:
                for event, value in stream_with_fallback(req, messages, provider, trace):
                    yield f"event: {event}\ndata: {dumps(value, ensure_ascii=False)}\n\n"
            finally:
                if trace["status"] == "pending":
                    trace["status"] = "interrupted"

        return StreamingResponse(
            frames(),
            media_type="text/event-stream",
            headers={"X-Request-ID": trace["request_id"]},
        )

    return api


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    sample = {"model": PRIMARY, "messages": [{"role": "user", "content": "打车能报销吗？"}]}
    provider = FakeProvider(
        [TimeoutError(), TimeoutError(), QUERY],
        [[TimeoutError()], ["核对凭证"], ["可以报销，但", TimeoutError()]],
    )
    with TestClient(create_app(provider, lambda _: None)) as client:
        print(client.post("/v1/llm", json=sample).json()["content"])
        for _ in range(2):
            client.post("/v1/llm/stream", json=sample)
        for r in client.get("/v1/traces").json():
            print(" → ".join(r["attempts"]), r["status"])
