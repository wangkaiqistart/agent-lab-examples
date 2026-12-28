import json
from urllib.request import Request
from unittest import TestCase

test = TestCase()

def call_llm_api(prompt, token, transport):
    body = {"model": "example", "messages": [{"role": "user", "content": prompt}]}
    req = Request("https://example.invalid/v1/chat/completions", method="POST",
                  data=json.dumps(body).encode(), headers={
                      "Content-Type": "application/json", "Authorization": "Bearer " + token})
    for trial in range(2):
        status, payload = transport(req)
        if status == 429 and trial == 0:
            continue
        if status != 200:
            raise RuntimeError(status)
        try:
            choice = json.loads(payload)["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("unfinished")
            message = choice["message"]
            answer = message["content"]
            if (message.get("refusal") or message.get("tool_calls")
                    or message.get("function_call") is not None):
                raise ValueError("not a text answer")
        except (ValueError, TypeError, IndexError, KeyError) as exc:
            raise ValueError("invalid response") from exc
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("empty answer")
        return answer

responses = iter([(429, ""), (200, '{"choices":[{"message":{"content":"OK"},"finish_reason":"stop"}]}')])
def fake(req):
    test.assertEqual(req.get_method(), "POST")
    test.assertEqual(req.selector, "/v1/chat/completions")
    test.assertEqual(req.get_header("Authorization"), "Bearer sample")
    test.assertEqual(req.get_header("Content-type"), "application/json")
    test.assertEqual(json.loads(req.data)["messages"][0]["content"], "ping")
    return next(responses)

test.assertEqual(call_llm_api("ping", "sample", fake), "OK")
for response, error in [((401, ""), RuntimeError), ((200, "{"), ValueError),
                        ((200, '{"choices":[{"message":{"content":"拟查询","refusal":"拒答"},"finish_reason":"stop"}]}'), ValueError),
                        ((200, '{"choices":[{"message":{"content":"拟查询","tool_calls":[{}]},"finish_reason":"stop"}]}'), ValueError),
                        ((200, '{"choices":[{"message":{"content":"拟查询","function_call":{}},"finish_reason":"stop"}]}'), ValueError),
                        ((200, '{"choices":[]}'), ValueError), ((200, '{}'), ValueError),
                        ((200, '{"choices":[{"message":{"content":"半句"},"finish_reason":"length"}]}'), ValueError)]:
    once = iter([response])
    try:
        call_llm_api("ping", "sample", lambda _: next(once))
    except error:
        pass
    else:
        raise AssertionError("响应必须被拒绝")
print("限流后成功｜401 不重试｜异常正文被拒绝")
