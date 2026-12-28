import random
import time
from retry import call_llm_api


def call_llm_api_v2(send, max_retries=3, base_delay=1.0, max_delay=30.0,
                    *, sleep=time.sleep, **policy):
    if not (0 <= base_delay <= max_delay < float("inf")):
        raise ValueError("退避参数不合法")

    def delay(attempt):
        base = base_delay * 2 ** attempt
        return min(max_delay, base + random.uniform(0, base / 2))

    return call_llm_api(send, max_retries, sleep=sleep, delay=delay, **policy)
