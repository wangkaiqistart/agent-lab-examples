import asyncio
import json

import pytest
from events import RunEvent, encode_sse
from loop import start
from run_store import Run


def test_sse_line_break():
    data = {"delta": '订单\n"完成"'}
    wire = encode_sse(RunEvent("r", 1, "text.delta", data))
    assert wire.startswith(b"id: 1\nevent: text.delta\ndata: ")
    assert wire.endswith(b"\n\n")
    assert json.loads(wire.splitlines()[2][6:])["data"] == data


@pytest.mark.parametrize(
    "mode, attempts, status",
    [
        ("first", 2, "completed"),
        ("always", 2, "failed"),
        ("middle", 1, "failed"),
        ("missing", 1, "failed"),
    ],
)
def test_retry_boundary(mode, attempts, status):
    async def test():
        run = Run()

        async def stream(_):
            if mode == "always" or (mode == "first" and run.attempts == 1):
                raise TimeoutError
            yield {"choices": [{"delta": {"content": "你好"}}]}
            if mode == "middle":
                raise TimeoutError
            if mode != "missing":
                yield {"choices": [{"finish_reason": "stop"}]}

        start(run, "问", stream)
        await run.worker
        assert (run.attempts, run.status) == (attempts, status)
        if mode == "middle":
            assert run.events[-1].data["partial_text"] == "你好"

    asyncio.run(test())
