"""用可控上游验证 HTTP 边界。样本只处理文本，不能直接代理任意厂商 API。"""

import json
import sqlite3
from pathlib import Path
from time import monotonic
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Response
from fastapi import Request as HTTPRequest
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, ValidationError
from router import Router


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    model: str = "smart"
    messages: list[dict[str, str]] | None = None
    input: str | None = None
    version: str = "v1"
    language: str = "Python"
    stream: bool = False


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    risk: Literal["low", "high"]


def prepare_body(body, api):
    """两个端点约定不同的任务字段。
    模板版本与变量均在访问上游前检查。"""
    if api == "chat":
        if (
            body.input is not None
            or not body.messages
            or body.messages[-1].get("role") != "user"
        ):
            raise HTTPException(422, "missing_message")
        task = body.messages[-1].get("content", "")
    else:
        if body.messages is not None:
            raise HTTPException(422, "bad_protocol")
        task = body.input or ""
    if (
        not task.strip()
        or body.version not in ("v1", "v2")
        or body.language not in ("Python", "Go")
    ):
        raise HTTPException(422, "prompt_render_error")
    template = {"v1": "审查 {} 代码", "v2": "仅报告 {} 的可验证风险"}
    return {"instructions": template[body.version].format(body.language), "task": task}


def call_json(router, send, paths, request, record):
    """传输超时与模型给错字段是两条路径。
    前者消耗每条路由的尝试预算，后者带反馈做一次纠正。"""
    for name in paths:
        for _ in range(router.rules["attempts"]):
            try:
                raw = send(name, request)
                router.observe(name, True, monotonic())
            except TimeoutError:
                router.observe(name, False, monotonic())
                record(name, "timeout")
                continue
            try:
                result = Review.model_validate_json(raw)
            except ValidationError:
                record(name, "invalid")
                # 单独的修复机会。不会重新进入传输重试循环。
                try:
                    fixed = send(name, {**request, "feedback": "risk 只能选 low 或 high"})
                    result = Review.model_validate_json(fixed)
                except ValidationError as exc:
                    record(name, "invalid")
                    raise HTTPException(422, "bad_review") from exc
                except TimeoutError as exc:
                    record(name, "repair_timeout")
                    raise HTTPException(503, "repair_timeout") from exc
            record(name, "ok")
            return result.model_dump_json()
    raise HTTPException(503, "unavailable")


def stream(paths, send, request, record):
    """首个增量发出后断线就返回失败帧。
    不把下一家返回的全文追加到当前回答。"""
    for name in paths:
        emitted = False
        try:
            for part in send(name, request):
                if isinstance(part, Exception):
                    raise part
                if not part:
                    continue
                emitted = True
                yield "data: " + json.dumps({"delta": part}, ensure_ascii=False) + "\n\n"
            if emitted:
                record(name, "ok")
                yield "data: [DONE]\n\n"
                return
            record(name, "empty")
        except TimeoutError:
            record(name, "interrupted" if emitted else "timeout")
            if emitted:
                break
    yield "event: failed\ndata: {}\n\n"


def create_app(db_file, send, identity, limit=10):
    """使用给定的本地文件。身份值仅用于测试入口，勿将本示例开放到公网。"""
    api = FastAPI()
    router = Router()
    remaining = limit
    with sqlite3.connect(db_file) as db:
        db.execute("CREATE TABLE IF NOT EXISTS calls (request_id,provider,status,version)")
    db.close()

    @api.post("/v1/chat/completions")
    @api.post("/v1/responses")
    async def invoke(
        body: Request,
        response: Response,
        http: HTTPRequest,
        x_demo_user: str | None = Header(None),
    ):
        nonlocal remaining
        if not identity or x_demo_user != identity:
            raise HTTPException(401, "missing_identity")
        if remaining <= 0:
            raise HTTPException(429, "limit")
        remaining -= 1
        api_type = "responses" if http.url.path.endswith("/responses") else "chat"
        request = prepare_body(body, api_type)
        paths = router.candidates(body.model, api_type, monotonic())
        if not paths:
            raise HTTPException(503, "no_route")
        rid = uuid4().hex

        def record(provider, status):
            # 只写可核对的元数据。每次提交独立于下一次模型调用。
            conn = sqlite3.connect(db_file)
            try:
                with conn:
                    conn.execute(
                        "INSERT INTO calls VALUES(?,?,?,?)",
                        (rid, provider, status, body.version),
                    )
            finally:
                conn.close()

        if body.stream:
            return StreamingResponse(
                stream(paths, send, request, record),
                media_type="text/event-stream",
                headers={"X-Request-ID": rid},
            )
        response.headers["X-Request-ID"] = rid
        try:
            text = call_json(router, send, paths, request, record)
        except HTTPException as exc:
            # FastAPI 为异常另建响应。保留同一编号，调用方才能查到失败的每次尝试。
            exc.headers = {**(exc.headers or {}), "X-Request-ID": rid}
            raise
        return (
            {"output_text": text}
            if api_type == "responses"
            else {"choices": [{"message": {"content": text}}]}
        )

    return api


def history(db_file):
    conn = sqlite3.connect(db_file)
    try:
        return conn.execute("SELECT * FROM calls ORDER BY rowid").fetchall()
    finally:
        conn.close()


def demo():
    from tempfile import TemporaryDirectory
    from unittest.mock import Mock

    from fastapi.testclient import TestClient

    with TemporaryDirectory() as folder:
        path = Path(folder) / "ledger.db"
        provider = Mock(side_effect=[TimeoutError(), TimeoutError(), '{"risk":"high"}'])
        with TestClient(create_app(path, provider, "reader")) as c:
            r = c.post(
                "/v1/chat/completions",
                headers={"X-Demo-User": "reader"},
                json={"messages": [{"role": "user", "content": "审查除法函数"}]},
            )
            r.raise_for_status()
            print("建议", r.json()["choices"][0]["message"]["content"])
            for rid, name, status, v in history(path):
                if rid == r.headers["X-Request-ID"]:
                    print(name, status, v)


if __name__ == "__main__":
    demo()
