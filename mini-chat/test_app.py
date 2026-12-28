import asyncio
import json
import logging

import app as service
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    service.app.state.drafts = {}
    with TestClient(service.app) as current:
        yield current


def question(content="周五发版吗", model="echo"):
    return {"messages": [{"role": "user", "content": content}], "model": model}


def decode(response):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    for frame in response.text.strip().split("\n\n"):
        name, body = frame.splitlines()
        yield name.removeprefix("event: "), json.loads(body.removeprefix("data: "))


def test_probe_and_models(client):
    assert client.get("/health/live").json() == {"alive": True}
    assert client.get("/health/ready").json()["ready"]
    assert client.get("/models").json()["models"] == ["echo", "brief"]


@pytest.mark.parametrize(
    "body",
    [
        {"messages": []},
        {"messages": [{"role": "assistant", "content": "好"}]},
        {"messages": [{"role": "system", "content": "额外指令"}]},
        {"messages": question()["messages"] * 13},
        {**question(), "extra": True},
        question("  "),
        question("字" * 501),
        question(model="missing"),
    ],
)
def test_invalid_request_fails_before_stream(client, body):
    result = client.post("/chat/stream", json=body)
    assert result.status_code == 422
    assert result.headers["content-type"].startswith("application/json")


def test_draft_crud(client):
    saved = client.post("/drafts", json=question())
    assert saved.status_code == 201
    key = saved.json()["id"]
    path = "/drafts/" + key
    assert client.get("/drafts?limit=1").json()["ids"] == [key]
    assert client.get("/drafts?limit=0").status_code == 422
    assert client.get(path).json() == question()
    assert client.put(path, json=question("已修改")).json() == question("已修改")
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
    assert client.delete(path).status_code == 404


def test_no_accidental_insert(client):
    assert client.put("/drafts/missing", json=question()).status_code == 404
    assert client.get("/drafts").json() == {"ids": []}


@pytest.mark.parametrize(
    ("model", "answer"),
    [
        ("echo", "回声：周五发版吗？\n几点开始"),
        ("brief", "摘录：周五发版吗？\n几…"),
    ],
)
def test_complete_and_stream_agree(client, model, answer):
    payload = question(" 周五发版吗？\n几点开始 ", model)
    full = client.post("/chat", json=payload)
    stream = client.post("/chat/stream", json=payload)
    events = list(decode(stream))
    assert [kind for kind, _ in events] == ["delta", "delta", "done"]
    assert [data["seq"] for kind, data in events if kind == "delta"] == [1, 2]
    assert events[-1][1] == {"sent": 2}
    assert "".join(d["text"] for k, d in events if k == "delta") == answer
    assert full.json() == {"model": model, "content": answer}
    assert stream.headers["x-request-id"] != full.headers["x-request-id"]


async def timeout_after_first(_):
    yield "部分内容"
    raise TimeoutError()


def test_failure_after_output_does_not_restart(client, monkeypatch):
    """首段已经发出后超时，服务会重新生成一份回复吗？

    把生成器替换为首段后超时的版本。
    解码后只能看到一个序号为 1 的 delta 和一个 sent 为 1 的 failed，不能再出现第二次开头或正常结束。
    """
    monkeypatch.setattr(service, "chunks", timeout_after_first)
    events = list(decode(client.post("/chat/stream", json=question())))
    assert events == [
        ("delta", {"seq": 1, "text": "部分内容"}),
        ("failed", {"code": "TIMEOUT", "sent": 1}),
    ]


def test_uncommitted_response_can_change_status(client, monkeypatch):
    monkeypatch.setattr(service, "chunks", timeout_after_first)
    assert client.post("/chat", json=question()).status_code == 504


def test_cancellation_is_propagated(monkeypatch):
    async def cancelled(_):
        yield "开头"
        raise asyncio.CancelledError()

    async def consume():
        stream = service.events(service.Chat.model_validate(question()), "local")
        assert (await anext(stream)).startswith("event: delta")
        with pytest.raises(asyncio.CancelledError):
            await anext(stream)

    monkeypatch.setattr(service, "chunks", cancelled)
    asyncio.run(consume())


def test_log_has_request_id_without_message(client, caplog):
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        result = client.post("/chat/stream", json=question("不写进日志的文字"))
    observed = [json.loads(r.message) for r in caplog.records if r.name == "uvicorn.error"]
    assert {row["phase"] for row in observed} == {"response_start", "done"}
    assert {row["request_id"] for row in observed} == {result.headers["x-request-id"]}
    assert "不写进日志的文字" not in caplog.text


def test_supplied_exchange(client):
    from pathlib import Path

    folder = Path(__file__).parent
    response = client.post(
        "/chat/stream", json=json.loads((folder / "question.json").read_text())
    )
    assert response.text == (folder / "response.sse").read_text()


def test_reproduce_examples():
    from pathlib import Path
    from runpy import run_path

    for filename in ("check_drafts.py", "check_invalid.py"):
        service.app.state.drafts = {}
        run_path(str(Path(__file__).with_name(filename)))


def test_loopback_rejects_repeated_sequence():
    from check_http import check_frames

    # 即使最终文字相同，帧序号重复也说明传输协议已被破坏。
    frames = [
        ("delta", {"seq": 1, "text": "周"}),
        ("delta", {"seq": 1, "text": "五"}),
        ("done", {"sent": 2}),
    ]
    with pytest.raises(AssertionError):
        check_frames(frames, "周五")
    frames[1][1]["seq"] = 2
    check_frames(frames, "周五")
