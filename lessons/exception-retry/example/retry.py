from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from sys import float_info
import time

import httpx

TRANSIENT = {429, 500, 502, 503, 504}


def retry_after(value, now):
    if value is None:
        return 0
    value = value.strip()
    if value.isascii() and value.isdigit():
        digits = value.lstrip("0") or "0"
        if len(digits) > 9:
            raise ValueError("等待秒数超出示例范围")
        return int(digits)
    until = parsedate_to_datetime(value)
    if until.tzinfo is None:
        raise ValueError("日期需要时区")
    return max(0, (until - now()).total_seconds())


def call_llm_api(send, max_retries=3, *, sleep=time.sleep, delay=None,
                 clock=time.monotonic, budget=60, now=lambda: datetime.now(timezone.utc)):
    if type(max_retries) is not int or max_retries < 0:
        raise ValueError("重试次数应为非负整数")
    if type(budget) not in (float, int) or not 0 < budget <= float_info.max:
        raise ValueError("预算应为有限正数")
    deadline = clock() + budget
    for attempt in range(max_retries + 1):
        try:
            response = send()
            response.raise_for_status()
        except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
            hint = None
            if isinstance(exc, httpx.HTTPStatusError):
                if exc.response.status_code not in TRANSIENT:
                    raise
                hint = exc.response.headers.get("Retry-After")
            if attempt == max_retries:
                raise RuntimeError(f"请求 {attempt + 1} 次仍未成功") from exc
            try:
                minimum = retry_after(hint, now)
            except (TypeError, ValueError, OverflowError):
                raise RuntimeError("无法读取 Retry-After") from exc
            local = delay(attempt) if delay else 2 ** attempt
            wait = max(minimum, local)
            if wait >= deadline - clock():
                raise RuntimeError("预算不足以再次请求") from exc
            sleep(wait)
            if clock() >= deadline:
                raise RuntimeError("等待后已无预算") from exc
        else:
            return response.json()
