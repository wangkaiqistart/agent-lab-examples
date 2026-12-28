import asyncio

import pytest
from app import create_app
from events import TERMINAL
from fastapi.testclient import TestClient
from loop import start
from run_store import Run


def test_cancel_http():
    async def slow(_):
        await asyncio.sleep(20)
        yield {"choices": [{"finish_reason": "stop"}]}

    with TestClient(create_app(slow)) as client:
        key = client.post("/v1/runs", json={"prompt": "问"}).json()["run_id"]
        url = "/v1/runs/" + key
        assert client.post(url + "/cancel").json() == {"status": "cancelling"}
        result = client.get(url + "/events").text
        assert result.count("event: run.cancelled") == 1
        assert "run.completed" not in result
        assert client.post(url + "/cancel").json() == {"status": "cancelled"}


@pytest.mark.parametrize("when", ["before_start", "midway", "after_end"])
def test_only_one_terminal(when):
    async def test():
        delivered = asyncio.Event()
        release = asyncio.Event()
        released = asyncio.Event()

        async def controlled(_):
            try:
                yield {"choices": [{"delta": {"content": "首段"}}]}
                delivered.set()
                await release.wait()
                yield {"choices": [{"finish_reason": "stop"}]}
            finally:
                released.set()

        run = Run()
        start(run, "测试", controlled)
        if when != "before_start":
            await delivered.wait()
            release.set()
        if when == "after_end":
            await run.worker
        run.cancel()
        await asyncio.gather(run.worker, return_exceptions=True)
        terminal = [e for e in run.events if e.type in TERMINAL]
        assert len(terminal) == 1
        assert run.status == ("completed" if when == "after_end" else "cancelled")
        if when == "midway":
            assert terminal[0].data["partial_text"] == "首段"
            assert released.is_set()
        with pytest.raises(RuntimeError):
            run.emit("text.delta", delta="迟到的文本")
        with pytest.raises(ValueError):
            start(run, "又发了一次", controlled)

    asyncio.run(asyncio.wait_for(test(), 2))
