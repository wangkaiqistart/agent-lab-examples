from datetime import datetime, timezone
from unittest.mock import Mock, patch
import httpx

from retry import call_llm_api
from jitter import call_llm_api_v2
from policy import retry_on_failure


def decorated(send, max_retries=3, **policy):
    @retry_on_failure(max_retries, **policy)
    def request():
        return send()
    return request()


def reply(code, hint=None, body=b'{"answer":"ok"}'):
    req = httpx.Request("GET", "https://example.invalid/orders")
    headers = {"Retry-After": hint} if hint else {}
    return httpx.Response(code, request=req, content=body, headers=headers)


def fails(kind, func):
    try:
        func()
    except kind as exc:
        return exc
    raise AssertionError("应该报告失败")


for invoke in [call_llm_api, call_llm_api_v2, decorated]:
    for code in (400, 401, 403, 501):
        waits = []
        send = Mock(return_value=reply(code))
        exc = fails(httpx.HTTPStatusError, lambda: invoke(send, sleep=waits.append))
        assert exc.response.status_code == code and send.call_count == 1 and not waits

    waits = []
    send = Mock(return_value=reply(503))
    exc = fails(RuntimeError, lambda: invoke(send, max_retries=0, sleep=waits.append))
    assert exc.__cause__.response.status_code == 503
    assert send.call_count == 1 and not waits

    for hint in ("5", "Fri, 02 Jan 2026 08:00:05 GMT"):
        waits = []
        send = Mock(return_value=reply(429, hint))
        now = lambda: datetime(2026, 1, 2, 8, 0, tzinfo=timezone.utc)
        exc = fails(RuntimeError, lambda: invoke(send, sleep=waits.append, now=now))
        assert exc.__cause__.response.status_code == 429
        assert send.call_count == 4 and len(waits) == 3 and min(waits) >= 5

    errors = [httpx.ReadTimeout(str(i)) for i in range(4)]
    waits = []
    send = Mock(side_effect=errors)
    exc = fails(RuntimeError, lambda: invoke(send, sleep=waits.append))
    assert exc.__cause__ is errors[-1] and send.call_count == 4 and len(waits) == 3

    waits = []
    send = Mock(side_effect=[httpx.ReadTimeout("timeout"), reply(200)])
    assert invoke(send, max_retries=1, sleep=waits.append) == {"answer": "ok"}
    assert send.call_count == 2 and len(waits) == 1
    for code, hint, budget in [(503, "10", 5), (429, "invalid", 60), (429, "9" * 360, 60)]:
        waits = []
        send = Mock(return_value=reply(code, hint))
        exc = fails(RuntimeError, lambda: invoke(send, budget=budget, sleep=waits.append))
        assert exc.__cause__.response.status_code == code
        assert send.call_count == 1 and not waits

    send = Mock(return_value=reply(200, body=b"{"))
    fails(ValueError, lambda: invoke(send, sleep=waits.append))
    assert send.call_count == 1 and not waits
    send = Mock(return_value=reply(503))
    clock = Mock(side_effect=[0, 0, 7])
    exc = fails(RuntimeError, lambda: invoke(send, sleep=waits.append, budget=6, clock=clock))
    assert send.call_count == 1 and len(waits) == 1 and "等待后" in str(exc)

with patch("jitter.random.uniform", return_value=1):
    waits = []
    send = Mock(side_effect=[reply(503), reply(200)])
    call_llm_api_v2(send, base_delay=2, max_delay=2, sleep=waits.append)
    assert waits == [2]
print("三种写法都遵守重试上限，认证失败只发一次")
