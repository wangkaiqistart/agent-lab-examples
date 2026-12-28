import time
import httpx

def call_llm_api(prompt, api_key, *, transport=None, sleep=time.sleep):
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"}
    body = {"model": "gpt-4o", "messages": [{"role": "user", "content": prompt}]}
    retries = {429: [1, 2, 4], 500: [2, 2]}
    with httpx.Client(transport=transport, timeout=30) as client:
        while True:
            response = client.post(url, headers=headers, json=body)
            waits = retries.get(response.status_code)
            if not waits:
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
            sleep(waits.pop(0))

if __name__ == "__main__":
    def run(codes):
        waits, calls = [], []
        def respond(request):
            calls.append(request.url.path)
            return httpx.Response(codes[len(calls) - 1], json={"choices": [{"message": {"content": "ok"}}]})
        try:
            output = call_llm_api("hi", "offline", transport=httpx.MockTransport(respond), sleep=waits.append)
        except httpx.HTTPStatusError as exc:
            output = exc.response.status_code
        return output, waits, len(calls)

    assert run([429, 429, 200]) == ("ok", [1, 2], 3)
    assert run([401]) == (401, [], 1)
    assert run([500] * 3) == (500, [2, 2], 3)
    assert run([429] * 4) == (429, [1, 2, 4], 4)
    print("限流退避、服务故障上限与鉴权失败均通过")
