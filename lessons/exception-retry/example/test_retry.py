from unittest.mock import Mock
import httpx
from retry import call_llm_api
from jitter import call_llm_api_v2
from policy import retry_on_failure


def decorated(send, max_retries, sleep):
    @retry_on_failure(max_retries, sleep=sleep)
    def request():
        return send()
    return request()


def reply(code):
    return httpx.Response(code, request=httpx.Request("POST", "https://example.invalid"),
                          json={"answer": "ok"}, headers={"Retry-After": "5"})


for invoke in [call_llm_api, call_llm_api_v2, decorated]:
    waits = []
    send = Mock(return_value=reply(429))
    try:
        invoke(send, max_retries=3, sleep=waits.append)
    except RuntimeError as exc:
        assert exc.__cause__.response.status_code == 429
        assert send.call_count == 4 and len(waits) == 3 and min(waits) >= 5
    else:
        raise AssertionError("重试耗尽却未报告失败")
    send = Mock(return_value=reply(401))
    waits.clear()
    try:
        invoke(send, max_retries=3, sleep=waits.append)
    except httpx.HTTPStatusError as exc:
        assert exc.response.status_code == 401 and send.call_count == 1 and not waits
    else:
        raise AssertionError("认证失败不应被吞掉")
    send = Mock(side_effect=[httpx.ReadTimeout("timeout"), reply(200)])
    assert invoke(send, max_retries=1, sleep=waits.append) == {"answer": "ok"}
    assert send.call_count == 2 and len(waits) == 1
print("三种写法都遵守重试上限，认证失败只发一次")
