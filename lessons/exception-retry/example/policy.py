import functools
import time
from jitter import call_llm_api_v2


def retry_on_failure(max_retries=3, *, sleep=time.sleep, **policy):
    def decorate(send):
        @functools.wraps(send)
        def wrapped(*args, **kwargs):
            return call_llm_api_v2(lambda: send(*args, **kwargs), max_retries,
                                   sleep=sleep, **policy)
        return wrapped
    return decorate
