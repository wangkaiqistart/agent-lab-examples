import time
import httpx


def call_llm_api(prompt, api_key, *, transport, sleep=time.sleep):
    waits = {429: [1, 2, 4], 500: [2, 2]}
    data = {"model": "demo", "messages": [{"role": "user", "content": prompt}]}
    with httpx.Client(transport=transport, timeout=10) as client:
        for attempt in range(4):
            reply = client.post(
                "https://example.invalid/v1/chat/completions", json=data,
                headers={"Authorization": f"Bearer {api_key}"},
            )
            delays = waits.get(reply.status_code)
            if delays and attempt < 3:
                sleep(delays.pop(0))
                continue
            reply.raise_for_status()
            try:
                first = reply.json()["choices"][0]
                message = first["message"]
                text = message["content"]
                reason = first["finish_reason"]
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                raise ValueError("响应结构异常") from exc
            if (reason != "stop" or message.get("refusal") or message.get("tool_calls")
                    or message.get("function_call") is not None
                    or not isinstance(text, str) or not text.strip()):
                raise ValueError("没有完整文本")
            return text


if __name__ == "__main__":
    def run(codes, extra=None):
        delays, requests = [], []
        def respond(request):
            requests.append(request)
            row = {"message": {"content": "ok", **(extra or {})}, "finish_reason": "stop"}
            return httpx.Response(codes[len(requests)-1], json={"choices": [row]})
        try:
            output = call_llm_api("查单", "offline", transport=httpx.MockTransport(respond),
                                  sleep=delays.append)
        except httpx.HTTPStatusError as exc:
            output = exc.response.status_code
        return output, delays, len(requests)

    assert run([429, 429, 200]) == ("ok", [1, 2], 3)
    assert run([401]) == (401, [], 1)
    assert run([500] * 3) == (500, [2, 2], 3)
    assert run([429] * 4) == (429, [1, 2, 4], 4)
    assert run([500, 429, 500, 429]) == (429, [2, 1, 2], 4)
    for extra in ({"refusal": "拒答"}, {"tool_calls": [{"id": "t1"}]}, {"function_call": {}}):
        try:
            run([200], extra)
        except ValueError:
            continue
        raise AssertionError("把拒答或工具请求当成了完整文本")
    print("限流退避、服务故障上限与鉴权失败均通过")
