import json
from urllib.request import Request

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
            answer = json.loads(payload)["choices"][0]["message"]["content"]
        except (ValueError, TypeError, IndexError, KeyError) as exc:
            raise ValueError("invalid response") from exc
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("empty answer")
        return answer

responses = iter([(429, ""), (200, '{"choices":[{"message":{"content":"OK"}}]}')])
def fake(req):
    assert req.get_method() == "POST" and req.selector == "/v1/chat/completions"
    assert req.get_header("Authorization") == "Bearer sample"
    assert req.get_header("Content-type") == "application/json"
    assert json.loads(req.data)["messages"][0]["content"] == "ping"
    return next(responses)

assert call_llm_api("ping", "sample", fake) == "OK"
for response, error in [((401, ""), RuntimeError), ((200, "{"), ValueError),
                        ((200, '{"choices":[]}'), ValueError), ((200, '{}'), ValueError)]:
    once = iter([response])
    try:
        call_llm_api("ping", "sample", lambda _: next(once))
    except error:
        pass
    else:
        raise AssertionError("响应必须被拒绝")
print("限流后成功｜401 不重试｜异常正文被拒绝")
