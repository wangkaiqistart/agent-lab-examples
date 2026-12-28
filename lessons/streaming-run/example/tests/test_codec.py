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


@pytest.mark.parametrize(
    "delta, reason, extra, partial",
    [
        ({"content": "前缀"}, "length", {"finish_reason": "stop"}, "前缀"),
        ({"content": "前缀"}, "stop", {"delta": {"content": "续写"}}, "前缀"),
        ({"content": "前缀"}, "stop", {"delta": {"role": "assistant"}}, "前缀"),
        ({"content": "  "}, "stop", None, "  "),
        ({"refusal": "拒答"}, "stop", None, ""),
        ({"content": "文字", "tool_calls": ["查单"]}, "stop", None, ""),
        ({"content": "文字", "function_call": {"name": "查单"}}, "stop", None, ""),
    ],
)
def test_only_usage_may_follow_the_last_choice(delta, reason, extra, partial):
    async def test():
        run = Run()

        async def stream(_):
            yield {"choices": [{"delta": delta, "finish_reason": reason}]}
            if extra is not None:
                yield {"choices": [extra]}
            yield {"choices": [], "usage": {"total_tokens": 9}}

        start(run, "问", stream)
        await run.worker
        assert run.status == "failed"
        assert run.events[-1].data["partial_text"] == partial
        assert len([e for e in run.events if e.type == "run.failed"]) == 1
        assert "".join(
            e.data["delta"] for e in run.events if e.type == "text.delta"
        ) == partial

    asyncio.run(test())
