import time
import httpx

TRANSIENT = {429, 500, 502, 503, 504}


def call_llm_api(send, max_retries=3, *, sleep=time.sleep, delay=None):
    if type(max_retries) is not int or max_retries < 0:
        raise ValueError("重试次数应为非负整数")
    for attempt in range(max_retries + 1):
        try:
            response = send()
            response.raise_for_status()
            return response.json()
        except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
            headers = {}
            if isinstance(exc, httpx.HTTPStatusError):
                if exc.response.status_code not in TRANSIENT:
                    raise
                headers = exc.response.headers
            if attempt == max_retries:
                raise RuntimeError(f"请求 {attempt + 1} 次仍未成功") from exc
            wait = delay(attempt) if delay else 2 ** attempt
            # 练习约定 Retry-After 以整秒给出。其他形式交给调用方处理。
            hint = headers.get("Retry-After")
            if hint is not None:
                if not hint.isascii() or not hint.isdigit():
                    raise RuntimeError("需单独解析 Retry-After") from exc
                wait = max(wait, int(hint))
            sleep(wait)
