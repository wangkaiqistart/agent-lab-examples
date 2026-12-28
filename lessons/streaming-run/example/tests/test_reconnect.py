import asyncio
import json

from app import create_app
from fastapi.testclient import TestClient
from loop import start
from run_store import Run


def rows(response):
    assert response.status_code == 200
    return [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def test_two_subscribers_one_generation():
    calls = []

    async def stream(prompt):
        calls.append(prompt)
        yield {"choices": [{"delta": {"content": None}}]}
        yield {"choices": [{"delta": {"content": "订"}}]}
        yield {"choices": [{"delta": {"content": "单"}, "finish_reason": "stop"}]}
        yield {"choices": [], "usage": {"output_tokens": 2}}

    with TestClient(create_app(stream)) as client:
        assert client.get("/v1/runs/absent/events").status_code == 404
        url = "/v1/runs"
        created = client.post(url, json={"prompt": "问"}).json()
        url += "/" + created["run_id"]
        events = rows(client.get(url + "/events"))
        assert [x["seq"] for x in events] == [0, 1, 2, 3]
        assert [x["type"] for x in events] == [
            "run.started",
            "text.delta",
            "text.delta",
            "run.completed",
        ]
        assert "ttft_ms" in events[1]["data"] and "ttft_ms" not in events[2]["data"]
        assert events[-1]["data"] == {"text": "订单", "usage": {"output_tokens": 2}}
        for n in [-1, 0, 1, 3]:
            resp = client.get(url + "/events", headers={"Last-Event-ID": str(n)})
            assert rows(resp) == events[n + 1 :]
        for n, code in [("4", 409), ("-2", 422), ("bad", 422)]:
            resp = client.get(url + "/events", headers={"Last-Event-ID": n})
            assert resp.status_code == code
        assert client.post(url + "/cancel").json()["status"] == "completed"
        assert calls == ["问"]


def test_disconnect_only_stops_reader():
    async def test():
        gate = asyncio.Event()

        async def source(_):
            yield {"choices": [{"delta": {"content": "首段"}}]}
            await gate.wait()
            yield {"choices": [{"finish_reason": "stop"}]}

        run = Run()
        start(run, "问", source)
        stream = run.subscribe(-1)
        assert b"run.started" in await anext(stream)
        assert b"text.delta" in await anext(stream)
        await stream.aclose()
        assert not run.closed
        gate.set()
        tail = [event async for event in run.subscribe(1)]
        assert len(tail) == 1 and b"run.completed" in tail[0]
        assert run.attempts == 1

    asyncio.run(asyncio.wait_for(test(), 2))
